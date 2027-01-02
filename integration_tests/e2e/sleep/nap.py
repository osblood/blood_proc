#!/usr/bin/env python3
"""Services that sleep, in a box of its own: nap.py GROUP. It starts hproc itself, because some cases kill it. The book: docs/hproc_sleep_specs, Testing."""
import json, os, pathlib, random, signal, socket, struct, subprocess, sys, threading, time

HOME = pathlib.Path.home()
VAR, SOCKETS = HOME / "hero/var", HOME / "hero/var/sockets/local"
NAP, AT, ROOM = "test_nap", SOCKETS / "test_nap/rpc_bin.sock", VAR / "test_nap"
CALL, REPLY, META, OPEN, INFO, REST, QUIET = 0x22, 0x23, 0x26, 0x2B, 0x2F, 0x30, 0x31
ASLEEP = -32070
wrong = 0
proc = None


def check(what, good, more=""):
    global wrong
    wrong += not good
    print("good " if good else "WRONG", what, "" if good else f": {more}", flush=True)


def until(test, seconds=15, pause=0.01):
    end = time.time() + seconds
    while time.time() < end:
        if x := test():
            return x
        time.sleep(pause)
    return None


# ---- the wire ----
def varint(n):
    out = b""
    while n >= 128:
        out, n = out + bytes([n & 127 | 128]), n >> 7
    return out + bytes([n])


def get(s, n):
    out = b""
    while len(out) < n:
        part = s.recv(n - len(out))
        if not part:
            raise ConnectionError("closed")
        out += part
    return out


def connect(path=AT, seconds=40):
    s = socket.socket(socket.AF_UNIX)
    s.settimeout(seconds)
    s.connect(str(path))
    return s


def send(s, body):
    s.sendall(struct.pack("<I", len(body)) + body)


def read(s):
    return get(s, struct.unpack("<I", get(s, 4))[0])


def exchange(body, path=AT):
    with connect(path) as s:
        send(s, body)
        return read(s)


def head(kind, last):
    return bytes([kind]) + bytes(16) + bytes([1, 0, 0, 0, 0, 0, 0, last]) + varint(1)


def call_bytes(words):
    w = words.encode()
    return head(CALL, 1) + varint(len(w)) + w


class Refused(Exception):
    pass


def text_of(m):
    """The answer to a call: a text, or an error with its code."""
    assert m[0] == REPLY, m
    if m[1]:
        # First the bits of what may be absent.
        n, at, shift = 0, 3, 0
        while True:
            b = m[at]
            n, at, shift = n | (b & 127) << shift, at + 1, shift + 7
            if b < 128:
                break
        raise Refused(m[1], (n >> 1) ^ -(n & 1), m[at:].decode(errors="replace"))
    n, at, shift = 0, 2, 0
    while True:
        b = m[at]
        n, at, shift = n | (b & 127) << shift, at + 1, shift + 7
        if b < 128:
            return m[at:at + n].decode()


def say(words):
    return text_of(exchange(call_bytes(words)))


# ---- hproc ----
def ask(domain, method, params=None, seconds=60):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}).encode()
    with connect(SOCKETS / "hero_proc/rpc.sock", seconds) as s:
        s.sendall(f"POST /api/{domain}/rpc HTTP/1.1\r\nHost: l\r\nContent-Type: application/json\r\nContent-Length: {len(body)}\r\nConnection: close\r\n\r\n".encode() + body)
        out = b""
        while part := s.recv(65536):
            out += part
    top, _, rest = out.partition(b"\r\n\r\n")
    if b"chunked" in top.lower():
        plain = b""
        while rest:
            n, _, rest = rest.partition(b"\r\n")
            n = int(n, 16)
            plain, rest = plain + rest[:n], rest[n + 2:]
            if not n:
                break
        rest = plain
    r = json.loads(rest)
    if "error" in r:
        raise Refused(r["error"])
    return r["result"]


def rest(sid=NAP):
    return ask("rest", "rest_get", {"sid": sid})


def state():
    return rest()["state"]


def sleep_now():
    r = ask("rest", "rest_sleep", {"sid": NAP})
    return r["state"]


def asleep(seconds=20):
    return until(lambda: state() == "asleep", seconds)


def events(kind=None):
    return [e for e in ask("rest", "rest_events", {"args": {"sid": NAP, "limit": 1000}}) if kind in (None, e["kind"])]


def mode(words):
    ROOM.mkdir(parents=True, exist_ok=True)
    (ROOM / "mode").write_text(words)


def starts():
    return int((ROOM / "starts").read_text())


def pids():
    return [int(p) for p in subprocess.run(["pgrep", "-x", NAP], capture_output=True, text=True).stdout.split()]


def begin(after="10s", on="on"):
    global proc
    log = open(HOME / "hproc.log", "a")
    proc = subprocess.Popen(["/opt/hero/bin/hproc", "--server"], stdout=log, stderr=log, stdin=subprocess.DEVNULL, env=dict(os.environ, HERO_SLEEP=on, HERO_SLEEP_AFTER=after), start_new_session=True)
    assert until(answers_ping, 20), "hproc does not start"


def answers_ping():
    try:
        return ask("system", "ping") is True
    except (OSError, ValueError, Refused):
        return False


def put(extra=None, **more):
    """The service, as `test_nap --start` would make it."""
    spec = {"name": NAP, "script": "exec /opt/hero/bin/test_nap --server", "interpreter": "bash", "is_process": True, "stop_timeout_ms": 3000, **(extra or {})}
    ask("jobs", "service_set", {"data": {"name": NAP, "status": "start", "restart": "on-failure", "class": "user", "processes": [spec], **more}})
    ask("jobs", "service_start", {"sid": NAP})


def up(seconds=10):
    def there():
        try:
            return say("echo hi") == "hi"
        except (OSError, Refused):
            return False
    return until(there, seconds)


def fresh():
    """Up, with a good program, and nobody chose anything."""
    mode("")
    ask("jobs", "service_stop", {"sid": NAP})
    put()
    ask("rest", "rest_set", {"req": {"sid": NAP}})
    assert up(), "the test service does not start"


# ---- the cases ----
def basic():
    """One sleep and one wake, and what a sleeper answers."""
    begin()
    put()
    check("it starts", up())
    r = until(lambda: (x := rest())["mode"] == "demand" and x, 10)
    check("it may sleep after ten quiet seconds", r and r["after_secs"] == 10 and r["source"] == "default" and r["state"] == "up", rest())
    meta = [exchange(bytes([META, p])) for p in range(3)]
    info = exchange(bytes([INFO]))
    say("write a")
    t = time.time()
    check("it sleeps by itself", asleep(20), rest())
    check("and not before its time", time.time() - t > 8, time.time() - t)
    check("no process is left", not pids(), pids())
    check("it ended in good order", (ROOM / "ended").exists() and not events("killed"))
    # 8: questions wake nobody
    begun = starts()
    s = connect()
    for _ in range(300):
        for q in (bytes([INFO]), bytes([REST]), bytes([META, 0])):
            send(s, q)
            read(s)
    check("INFO and META are as when it was up", exchange(bytes([INFO])) == info and [exchange(bytes([META, p])) for p in range(3)] == meta)
    try:
        text_of(exchange(bytes([QUIET]) + call_bytes("echo x")))
        check("a quiet call is refused", False)
    except Refused as e:
        check("a quiet call hears that it sleeps", e.args[:2] == (8, ASLEEP), e.args)
    check("the supervisor says it runs", ask("jobs", "service_status", {"sid": NAP})["state"] == "running", ask("jobs", "service_status", {"sid": NAP}))
    check("900 questions woke nobody", state() == "asleep" and starts() == begun)
    # The same connection that asked now calls.
    send(s, call_bytes("echo again"))
    check("a call on a connection that is open already is answered", text_of(read(s)) == "again")
    s.close()
    check("4: what the last call wrote is there", say("read") == "a", say("read"))
    r = rest()
    check("the wake is counted", r["wakes"] == 1 and r["state"] == "up" and r["last_wake_ms"] < 1000, r)
    print("      the wake took", r["last_wake_ms"], "ms")
    e = events("wake")
    check("the event says who called", e and e[0]["cause"] == "call" and e[0]["by"].startswith("python3"), e)
    # 6, 7, 26, 27
    sleep_now()
    s = connect()
    send(s, head(OPEN, 2) + varint(0) + varint(0))
    m = read(s)
    check("a live stream wakes it", m[:2] == bytes([REPLY, 0]), m)
    time.sleep(13)
    check("6: with an open stream it stays up", state() == "up" and until(lambda: rest()["streams"] == 1, 12), rest())
    s.close()
    check("6: after the stream it sleeps", asleep(40), rest())
    s = connect()
    send(s, call_bytes("slow 1500"))
    until(lambda: state() == "up", 5)
    time.sleep(0.2)
    ask("jobs", "service_stop", {"sid": NAP})
    check("7: a call that runs at a stop gets its answer", text_of(read(s)) == "slept 1500")
    s.close()
    # 22
    try:
        say("echo x")
        check("22: one that is stopped by hand stays stopped", False)
    except OSError:
        check("22: one that is stopped by hand stays stopped", state() == "stopped" and not pids())
    ask("jobs", "service_start", {"sid": NAP})
    up()
    check("26: sleep_now: the caller has its answer", say("sleep_now") == "good night")
    check("26: and then it sleeps, long before its time", asleep(5), rest())
    check("26: the event says that it wanted so", events("sleep")[0]["cause"] == "own", events("sleep")[:1])
    n = say("hold 0 a_build")
    try:
        sleep_now()
        check("it does not sleep while it holds", False)
    except Refused as e:
        check("it does not sleep while it holds, and says why", "a_build" in str(e), e)
    say(f"let_go {n}")
    try:
        say("fail_held")
    except Refused:
        pass
    check("27: a hold that ended with an error is over", sleep_now() == "asleep")
    ask("jobs", "service_stop", {"sid": NAP})
    check("one that sleeps and is stopped is gone", state() == "stopped" and not AT.exists())


def race():
    """1 and 3: callers all the time, while somebody puts it to sleep all the time."""
    begin()
    put()
    up()
    over, faults, done, slept = threading.Event(), [], [0], [0]
    lock = threading.Lock()

    def caller(k):
        rnd, n = random.Random(k), 0
        while not over.is_set():
            n += 1
            word = f"{k}_{n}"
            try:
                if rnd.random() < 0.3:
                    assert say(f"write {word}") == "written"
                    written.add(word)
                else:
                    got = say(f"echo {word}")
                    assert got == word, (got, word)
                with lock:
                    done[0] += 1
            except Exception as e:
                faults.append((word, repr(e)))
            time.sleep(rnd.choice([0, 0.001, 0.01, 0.05, 0.3]) * rnd.random() * 4)
    written = set()
    all_ = [threading.Thread(target=caller, args=(k,)) for k in range(12)]
    for t in all_:
        t.start()
    end = time.time() + 45
    tried = 0
    while time.time() < end and len(events("sleep")) < 300:
        tried += 1
        try:
            ask("rest", "rest_sleep", {"sid": NAP})
        except Refused:
            pass
        time.sleep(random.random() * 0.02)
    over.set()
    for t in all_:
        t.join()
    slept[0] = len(events("sleep"))
    print(f"      {done[0]} calls, {slept[0]} sleeps of {tried} tries, {starts()} starts")
    check("1: every call had its own answer", not faults, (len(faults), faults[:3]))
    check("1: it slept often", slept[0] >= 200, slept)
    check("1: all that was written is there", written <= set(say("read").split()), len(written))
    check("one process is left", len(pids()) == 1, pids())
    # 2
    sleep_now()
    begun, got = starts(), []

    def one(i):
        try:
            got.append(say(f"echo {i}") == str(i))
        except Exception as e:
            got.append(repr(e))
    many = [threading.Thread(target=one, args=(i,)) for i in range(1000)]
    for t in many:
        t.start()
    for t in many:
        t.join()
    check("2: 1000 callers at once: one start, 1000 answers", got.count(True) == 1000 and starts() == begun + 1, (got.count(True), starts() - begun, [g for g in got if g is not True][:3]))


def faults():
    """13 to 16, 19: it goes wrong."""
    begin()
    put()
    up()
    sleep_now()
    mode("crash")
    t = time.time()
    try:
        say("echo x")
        check("13: a broken program", False)
    except Refused as e:
        check("13: a broken program: the caller hears why", time.time() - t < 32 and e.args[0] == 8 and "does not start" in e.args[2], e.args)
    except OSError as e:
        check("13: a broken program: the caller hears why", False, repr(e))
    check("13: and it is not asleep any more", state() != "asleep", rest())
    check("13: the event says so", events("wake_failed"), events()[:2])
    fresh()
    sleep_now()
    mode("hang")
    t = time.time()
    try:
        say("echo x")
        check("14: one that hangs", False)
    except Refused as e:
        check("14: one that hangs: the caller hears it within 30 seconds", 25 < time.time() - t < 33 and "did not answer" in e.args[2], (time.time() - t, e.args))
    except OSError as e:
        check("14: one that hangs: the caller hears it within 30 seconds", False, (time.time() - t, repr(e)))
    fresh()
    mode("deaf")
    sleep_now()
    say("echo x")
    r = ask("rest", "rest_sleep", {"sid": NAP})
    check("15: one that does not stop is killed", r["state"] == "asleep" and len(events("killed")) == 1, events("killed"))
    mode("")
    say("echo x")
    time.sleep(4)
    r = rest()
    check("15: and then stays up, and says why", "killed" in r["why"], r)


def killed():
    """16, 17, 20, 25: hproc itself ends."""
    begin()
    put()
    up()
    sleep_now()
    proc.send_signal(signal.SIGKILL)
    proc.wait()
    begin()
    check("16: hproc was killed: who slept sleeps", state() == "asleep" and not pids(), rest())
    check("16: and a call is answered", say("echo back") == "back")
    for i in range(6):
        sleep_now()
        mode("slow 300")
        s = connect()
        send(s, call_bytes("echo x"))
        time.sleep(0.05 * i)
        proc.send_signal(signal.SIGKILL)
        proc.wait()
        s.close()
        mode("")
        begin()
        good = up(20)
        check(f"16: killed {50 * i} ms in a wake: it comes up again", good and len(pids()) == 1, (rest(), pids()))
    # 17
    sleep_now()
    over, bad, n = threading.Event(), [], [0]

    def caller():
        while not over.is_set():
            try:
                assert say("echo y") == "y"
                n[0] += 1
            except Exception as e:
                bad.append(repr(e))
            time.sleep(0.02)
    for turn in range(4):
        sleep_now() if turn == 0 else until(lambda: try_sleep(), 5)
        ts = [threading.Thread(target=caller) for _ in range(4)] if turn == 0 else []
        for t in ts:
            t.start()
        all_ = all_ + ts if turn else ts
        r = subprocess.run(["/opt/hero/bin/hproc", "--upgrade"], capture_output=True, text=True)
        check(f"17: an upgrade of hproc, turn {turn}", r.returncode == 0, r.stdout + r.stderr)
    time.sleep(1)
    over.set()
    for t in all_:
        t.join()
    check(f"17: no call failed while hproc was replaced ({n[0]} calls)", not bad and n[0] > 20, (len(bad), bad[:3]))
    sleep_now()
    s = connect()
    send(s, bytes([INFO]))
    read(s)
    r = subprocess.run(["/opt/hero/bin/hproc", "--upgrade"], capture_output=True, text=True)
    check("17: one that sleeps sleeps on", state() == "asleep" and not pids(), rest())
    send(s, call_bytes("echo over"))
    check("17: a connection of before is answered", text_of(read(s)) == "over")
    s.close()
    # 20: an orderly end, as at a stop of the computer
    sleep_now()
    proc.send_signal(signal.SIGTERM)
    proc.wait(30)
    begin()
    check("20: after an orderly end and a start it sleeps", state() == "asleep" and not pids(), rest())
    check("20: a call wakes it", say("echo z") == "z")
    say("wake_in 4")
    # Less than a minute: it stays up for it.
    until(lambda: rest()["state"] == "up", 2)
    say("wake_in 75")
    sleep_now()
    r = rest()
    check("25: it says when it wants to be up", r.get("wake_at"), r)
    proc.send_signal(signal.SIGKILL)
    proc.wait()
    return r


def try_sleep():
    try:
        return sleep_now()
    except Refused:
        return False


def time_up():
    """24: up at a time."""
    at_time([False])


def time_off():
    """25: up at a time, and hproc was off then."""
    at_time([True])


def at_time(offs):
    begin()
    put()
    up()
    for off in offs:
        begun, at = starts(), int(say("wake_in 66"))
        sleep_now()
        if off:
            proc.send_signal(signal.SIGKILL)
            proc.wait()
            time.sleep(max(at - time.time(), 0) + 1)
            at = time.time()
            begin()
        ok = until(lambda: starts() > begun, 80, 0.05)
        late = time.time() - at
        check(f"{'25: hproc was off at the time' if off else '24: up at the time'} ({late:.1f} s late)", ok and -1 < late < 2, (ok, late))
        up()
        check("the event says that it was the time", events("wake")[0]["cause"] == "time", events("wake")[:1])


def choices():
    """What people choose, what a service says, and when it is busy."""
    begin(on="off")
    put()
    up()
    r = until(lambda: (x := rest())["why"] and x, 5)
    check("off on this Hero: it stays up", r["mode"] == "always" and "off" in r["why"], r)
    r = ask("rest", "rest_set", {"req": {"sid": NAP, "after_secs": 10}})
    check("chosen for one: it sleeps there too", r["mode"] == "demand" and r["source"] == "chosen" and asleep(25) and rest()["source"] == "chosen", rest())
    for bad in ({"after_secs": 3}, {"after_secs": 99999999}, {"mode": "core"}):
        try:
            ask("rest", "rest_set", {"req": {"sid": NAP, **bad}})
            check(f"{bad} is refused", False)
        except Refused:
            check(f"{bad} is refused", True)
    r = ask("rest", "rest_set", {"req": {"sid": NAP, "mode": "always"}})
    check("always up, chosen while it sleeps: it wakes", until(lambda: state() == "up", 5), rest())
    time.sleep(13)
    check("and stays up", state() == "up" and rest()["why"].startswith("chosen"), rest())
    saved = ask("rows" if False else "jobs", "service_get", {"sid": NAP})["sleep"]
    check("the choice is kept with the service", saved["never_sleep"] is True, saved)
    proc.send_signal(signal.SIGTERM)
    proc.wait(30)
    begin()
    fresh()
    for m, word in (("stay_up", "always"), ("busy", "demand")):
        mode(m)
        ask("jobs", "service_restart", {"sid": NAP})
        up()
        r = until(lambda: (x := rest())["source"] in ("service", "default") and x.get("quiet_secs") is not None and x, 10)
        check(f"{m}: it says so", r and r["mode"] == word and "told to" in (r["why"] + " ".join(r["busy"])), rest())
        time.sleep(12)
        check(f"{m}: it stays up", state() == "up", rest())
    r = ask("rest", "rest_list")
    check("the list has it", [x["service"] for x in r] == [NAP], r)
    ask("jobs", "service_stop", {"sid": NAP})
    # One that is not ours: a plain program.
    ask("jobs", "service_set", {"data": {"name": NAP, "status": "start", "restart": "on-failure", "class": "user", "processes": [{"name": NAP, "script": "exec sleep 600", "interpreter": "bash", "is_process": True}]}})
    ask("jobs", "service_start", {"sid": NAP})
    time.sleep(13)
    check("a program that does not know the question stays up", state() == "up" and rest()["mode"] == "always" and rest()["source"] == "cannot" and "sleeps_in" not in rest(), rest())


def tool(*words):
    r = subprocess.run(["/opt/hero/bin/hproc", *words], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def more():
    """18, 19, the command line, and changes while it sleeps."""
    begin()
    put()
    up()
    until(lambda: "sleeps_in" in rest(), 5)
    code, said = tool("service", "sleep")
    check("the command line says when it sleeps", code == 0 and "sleeps in" in said, said)
    code, said = tool("service", "sleep", NAP)
    check("and puts it to sleep", code == 0 and "asleep" in said and state() == "asleep", said)
    code, said = tool("service", "list")
    check("the list has who sleeps", code == 0 and "asleep" in said and "running" in said, said)
    code, said = tool("service", "events", NAP)
    check("the events too", code == 0 and "sleep, by hand" in said, said)
    code, said = tool("service", "wake", NAP)
    check("and wakes it", code == 0 and state() == "up" and events("wake")[0]["cause"] == "hand", said)
    code, said = tool("service", "mode", NAP, "demand", "--after", "30m")
    check("the time is chosen", code == 0 and rest()["after_secs"] == 1800, said)
    code, said = tool("service", "mode", NAP, "sometimes")
    check("a wrong mode is refused", code != 0, said)
    code, said = tool("service", "mode", NAP, "default")
    check("and the choice is taken back", code == 0 and rest()["after_secs"] == 10, said)
    # 19
    sleep_now()
    mode("old")
    try:
        say("echo x")
        check("19: one that cannot take the door: who waits hears it", False)
    except Refused as e:
        check("19: one that cannot take the door: who waits hears it", e.args[0] == 8, e.args)
    check("19: and then it is started in the plain way", until(lambda: up(1), 15) and len(pids()) == 1, rest())
    fresh()
    # Somebody changes how it starts, while it sleeps.
    sleep_now()
    put({"script": "export TEST_WORD=new; exec /opt/hero/bin/test_nap --server"}) if False else ask("jobs", "service_set", {"data": {**ask("jobs", "service_get", {"sid": NAP}), "description": "changed"}})
    check("a change of its description does not wake it", state() == "asleep" and not pids(), rest())
    ask("jobs", "service_restart", {"sid": NAP})
    check("18: a restart wakes it", up() and len(pids()) == 1 and until(lambda: state() == "up", 5), rest())
    check("18: and the event says why", events("wake")[0]["cause"] == "needed", events("wake")[:1])
    sleep_now()
    ask("jobs", "service_start", {"sid": NAP})
    check("a start wakes it", until(lambda: state() == "up", 5) and len(pids()) == 1, rest())
    sleep_now()
    ask("jobs", "service_delete", {"sid": NAP})
    check("one that is removed while it sleeps leaves nothing", not AT.exists() and not pids() and ask("rest", "rest_list") == [])
    put()
    check("and can come back", up())
    # A service that needs a sleeper starts beside it.
    sleep_now()
    ask("jobs", "service_set", {"data": {"name": "test_needs", "status": "start", "restart": "on-failure", "class": "user", "dependency_names": [NAP], "processes": [{"name": "test_needs", "script": "exec sleep 600", "interpreter": "bash", "is_process": True}]}})
    ask("jobs", "service_start", {"sid": "test_needs"})
    check("one that requires it starts, and it sleeps on", until(lambda: ask("jobs", "service_status", {"sid": "test_needs"})["state"] == "running", 10) and state() == "asleep", ask("jobs", "service_status", {"sid": "test_needs"}))
    say("echo x")
    sleep_now()
    check("its sleep does not stop who requires it", ask("jobs", "service_status", {"sid": "test_needs"})["state"] == "running")


def before():
    """From an hproc of before this, and back to it while a service sleeps: what `hproc update` does."""
    global proc
    own = HOME / "bin/hproc"
    own.parent.mkdir()

    def becomes(which):
        subprocess.run(["cp", f"/opt/hero/bin/{which}", str(own) + ".new"], check=True)
        os.rename(str(own) + ".new", own)
    becomes("hproc_before")
    log = open(HOME / "hproc.log", "a")
    proc = subprocess.Popen([own, "--server"], stdout=log, stderr=log, stdin=subprocess.DEVNULL, env=dict(os.environ, HERO_SLEEP="on", HERO_SLEEP_AFTER="10s"), start_new_session=True)
    assert until(answers_ping, 20)
    put()
    check("it runs under the old one", up())
    pid = pids()
    becomes("hproc")
    r = subprocess.run([own, "--upgrade"], capture_output=True, text=True)
    check("the new one takes over, and the service runs on", r.returncode == 0 and pids() == pid and say("echo x") == "x", r.stdout + r.stderr)
    check("it sleeps now", asleep(25), rest())
    becomes("hproc_before")
    r = subprocess.run([own, "--upgrade"], capture_output=True, text=True)
    check("back to the old one: who slept is started", r.returncode == 0 and up(15) and len(pids()) == 1, (r.stdout + r.stderr, pids()))
    becomes("hproc")
    r = subprocess.run([own, "--upgrade"], capture_output=True, text=True)
    check("and forward again", r.returncode == 0 and up() and len(pids()) == 1, r.stdout + r.stderr)


def full():
    """21: the disk is full."""
    begin()
    put()
    up()
    say("write before")
    with open(HOME / "hero/fill", "wb", buffering=0) as f:
        try:
            while True:
                f.write(bytes(65536))
        except OSError:
            pass
        try:
            while True:
                f.write(b"x")
        except OSError:
            pass
    try:
        ask("rest", "rest_sleep", {"sid": NAP})
        slept = True
    except Refused as e:
        slept = False
        print("      it stays up:", str(e)[:150])
    check("21: nothing sleeps on a full disk", not slept and state() == "up" and len(pids()) == 1, rest())
    check("21: and it answers", say("echo x") == "x" and "before" in say("read"))
    (HOME / "hero/fill").unlink()
    check("21: with room again it sleeps and wakes", until(lambda: try_sleep() == "asleep", 10) and "before" in say("read"), rest())


def curve(what="sleep"):
    """Memory over thousands of sleeps and wakes, to look at by hand."""
    begin()
    put()
    up()
    end, i = time.time() + 75, 0
    while time.time() < end:
        if what == "sleep":
            sleep_now()
            say("echo x")
        elif what == "restart":
            ask("jobs", "service_restart", {"sid": NAP})
            up()
        else:
            rest()
        i += 1
        if i % (250 if what != "ask" else 20000) == 0:
            print(i, [l.split()[1] for l in open(f"/proc/{proc.pid}/status") if l[:5] in ("VmRSS", "RssAn")], flush=True)


def curve_restart():
    curve("restart")


def curve_ask():
    curve("ask")


def many():
    """23: thousands of sleeps and wakes leave nothing behind. Until about 2000 the caches of the rows fill."""
    begin()
    put()
    up()

    def weight():
        kb = next(int(l.split()[1]) for l in open(f"/proc/{proc.pid}/status") if l.startswith("VmRSS"))
        return len(os.listdir(f"/proc/{proc.pid}/fd")), kb
    first, took = None, []
    for i in range(4000):
        sleep_now()
        t = time.time()
        assert say(f"echo {i}") == str(i)
        took.append(time.time() - t)
        if i == 2500:
            first = weight()
    last = weight()
    took.sort()
    check(f"23: open files and memory are as before ({first} and {last})", last[0] <= first[0] + 2 and last[1] < first[1] + 6000)
    print(f"      a call to a sleeper: {took[2000] * 1000:.0f} ms in the middle, {took[3800] * 1000:.0f} ms for 95 of 100, {took[-1] * 1000:.0f} ms at most")
    check("only the newest 1000 events are kept", len(ask("rest", "rest_events", {"args": {"limit": 1000}})) == 1000)


if __name__ == "__main__":
    try:
        globals()[sys.argv[1]]()
    except Exception as e:
        import traceback
        traceback.print_exc()
        check(f"{sys.argv[1]} ends", False, repr(e))
    if wrong:
        print("---- the end of the log of hproc")
        print("\n".join((HOME / "hproc.log").read_text().splitlines()[-40:]))
    sys.exit(1 if wrong else 0)
