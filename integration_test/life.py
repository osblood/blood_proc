#!/usr/bin/env python3
"""The life of the supervisor itself: an upgrade in place, a reboot, a crash, an orderly end and a wipe. On `blood_proc`, never on the hero_proc
of this Hero. It starts and ends the program of this repo (target/hproc), and leaves it running, without rows."""
import json, os, pathlib, shutil, signal, subprocess, sys, time, uuid

repo = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(repo / "compatibility_test"))
from service import BLOOD, call  # noqa: E402

SOCKET = pathlib.Path.home() / "hero/var/sockets/local/blood_proc/rpc_bin.sock"
wrong = 0


def ask(domain, method, params=None):
    r = call(BLOOD, domain, method, params or {})
    return r


def check(what, good, more=""):
    global wrong
    wrong += not good
    print("good " if good else "WRONG", what, "" if good else more)


def until(test, seconds=15):
    end = time.time() + seconds
    while time.time() < end:
        if x := test():
            return x
        time.sleep(0.1)
    return None


def up():
    return until(lambda: ask("system", "ping") is True)


def start():
    log = open(repo / "target/server.log", "a")
    subprocess.Popen([repo / "target/hproc", "--server"], stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True, cwd=repo)
    return up()


def service(name, needs=()):
    # Says when it is told to stop, a moment later: so the order of stopping is seen in the log.
    script = f"trap 'sleep 0.4; echo ended {name} $(date +%s%N); exit 0' TERM; n=0; while true; do echo tick $n; n=$((n+1)); sleep 0.2; done"
    s = {"name": name, "status": "start", "restart": "always", "class": "user", "dependency_names": list(needs), "processes": [{"name": name, "script": script, "interpreter": "bash", "is_process": True, "stop_timeout_ms": 5000}]}
    return ask("jobs", "service_set", {"data": s})


def pid_of(name):
    m = ask("jobs", "service_status_full", {"sid": name})
    for j in m.get("jobs", []) if isinstance(m, dict) else []:
        if j["job"]["status"] == "running":
            return j["job"].get("pid")
    return None


def lines(name):
    return ask("logs", "log_tail", {"filter": {"service": name, "limit": 10000}})


def alive(pid):
    """One that ended and that we started ourselves stays as a zombie (Z) until we ask for it: that is not alive."""
    if sys.platform == "darwin":
        return subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()[:1] not in ("", "Z")
    try:
        return pathlib.Path(f"/proc/{pid}/stat").read_text().rsplit(") ", 1)[1][0] != "Z"
    except OSError:
        return False


def secrets():
    """A secret of hero_router reaches the process that declares it, and one that is not there stops the start. Its log does not show it."""
    key, value = "TEST_BLOOD_PROC_WORD", "test-word-" + os.urandom(6).hex()
    s = {"name": "test_life_secret", "status": "start", "restart": "never", "class": "user", "secrets": [key], "processes": [
        {"name": "test_life_secret", "script": f'echo "it has ${{#{key}}} letters"; echo "{key}=${key}"; exec sleep 60', "interpreter": "bash", "is_process": True}]}
    ask("jobs", "service_set", {"data": s})
    try:
        r = ask("jobs", "service_start", {"sid": s["name"]})
        check("a secret that is not set stops the start, by name", key in json.dumps(r) and "error" in r, r)
        subprocess.run(["lab", "secrets", "set", key, value], capture_output=True, check=True)
        ask("jobs", "service_start", {"sid": s["name"]})
        said = until(lambda: (x := lines(s["name"])) and len(x) > 1 and x) or []
        check("a secret reaches the process", f"it has {len(value)} letters" in said, said)
    finally:
        subprocess.run(["lab", "secrets", "delete", key], capture_output=True)
        ask("jobs", "service_stop", {"sid": s["name"]})
        ask("jobs", "service_delete", {"sid": s["name"]})


def idle():
    got = ask("pty", "pty_open", {"req": {"op_id": str(uuid.uuid4()), "name": "test_life_idle", "argv": ["sleep", "60"], "idle_close_after_ms": 1500}})
    sid = got.get("sid") or got.get("session", {}).get("sid")
    time.sleep(0.7)
    first = ask("jobs", "job_get", {"sid": sid}).get("status")
    over = until(lambda: (x := ask("jobs", "job_get", {"sid": sid}).get("status")) != "running" and x, 8)
    check("a terminal that nobody looks at is closed after its time", first == "running" and over, f"{got} {first} {over}")


def refused():
    """An upgrade to a program that cannot read the rows touches nothing. A stand-in for such a program takes the place of ours for a moment."""
    us, real, kept = ask("system", "info"), repo / "target/hproc", repo / "target/hproc.kept"
    tried = pathlib.Path.home() / "hero/var/blood_proc/blood_proc.sqlite.try"
    shutil.copy2(real, kept)  # the file itself must stay behind: the server follows its own file when that is moved
    try:
        for what, script, word in (("cannot read the rows", 'case $1 in --version) echo 9 ;; *) head -c 15 "${1#*=}" >&2; (stat -c " rights %a" "${1#*=}" 2>/dev/null || stat -f " rights %Lp" "${1#*=}") >&2; exit 1 ;; esac', "SQLite format 3 rights 600"),
                                   ("does not start", "exit 3", "--version failed")):
            stand_in = repo / "target/hproc.new"
            stand_in.write_text("#!/bin/bash\n" + script + "\n")
            stand_in.chmod(0o755)
            stand_in.replace(real)
            said = json.dumps(ask("system", "upgrade"))
            check(f"no upgrade to a program that {what}", word in said and "nothing was touched" in said, said)
    finally:
        kept.rename(real)
    now = ask("system", "info")
    check("the server goes on as it was", now["pid"] == us["pid"] and now["commit"] == us["commit"] and abs(int(now["started_at"]) - int(us["started_at"])) < 2, now)
    check("no copy of the rows is left", not list(tried.parent.glob(tried.name + "*")))


def main():
    if not (SOCKET.exists() and ask("system", "ping") is True):
        check("the server starts", start())
    secrets()
    idle()
    print(service("test_life_db"), service("test_life_api", ["test_life_db"]))
    for n in ("test_life_db", "test_life_api"):
        ask("jobs", "service_start", {"sid": n})
    db, api = until(lambda: pid_of("test_life_db"), 5), until(lambda: pid_of("test_life_api"), 5)
    check("both services run", db and api, f"{db} {api}")
    if wrong:
        sys.exit("the rest needs them")
    one = ask("jobs", "job_create", {"req": {"spec": {"name": "test_life_once", "script": "sleep 4; echo survived; exit 3", "interpreter": "bash"}}})
    time.sleep(0.5)

    refused()
    us = ask("system", "info")
    said = ask("system", "upgrade")
    check("upgrade answers", said.get("pid") == us["pid"] and said.get("kept") == 3, said)
    time.sleep(0.5)
    up()
    check("the same pid after an upgrade", ask("system", "info")["pid"] == us["pid"])
    check("the services never stopped", pid_of("test_life_db") == db and pid_of("test_life_api") == api)
    done = ask("jobs", "job_wait", {"req": {"sid": one, "timeout_ms": 8000}})
    check("a job goes over an upgrade, with its exit code and output", "survived" in str(ask("jobs", "job_logs", {"req": {"sid": one}})) and '"exit_code": 3' in json.dumps(done), done)
    time.sleep(0.5)
    ticks = [int(l[5:]) for l in lines("test_life_db") if l.startswith("tick ")]
    check("no line is lost or twice", ticks == list(range(len(ticks))) and len(ticks) > 15, ticks)

    before = time.time_ns()
    ask("system", "reboot")
    until(lambda: not alive(db), 10)
    up()
    new = until(lambda: pid_of("test_life_db"))
    check("a reboot stops the services and starts them again", not alive(db) and not alive(api) and new and new != db, f"{db} {new}")
    ended = sorted((int(l.split()[2]), l.split()[1]) for n in ("test_life_db", "test_life_api") for l in ask("logs", "log_find_content", {"filter": {"src": f"core.{n}"}}) if l.startswith("ended ") and int(l.split()[2]) > before)
    check("who needs another one is stopped first", [n for _, n in ended[:2]] == ["test_life_api", "test_life_db"], ended)

    until(lambda: pid_of("test_life_api"))
    db = pid_of("test_life_db")
    once = ask("jobs", "job_create", {"req": {"spec": {"name": "test_life_lone", "script": "sleep 3", "interpreter": "bash"}}})
    # Says nothing, so it does not notice that nobody listens any more.
    still = ask("jobs", "job_create", {"req": {"spec": {"name": "test_life_still", "script": "exec sleep 60", "interpreter": "bash", "is_process": True}}})
    quiet = until(lambda: ask("jobs", "job_get", {"sid": still}).get("pid"))
    os.kill(ask("system", "info")["pid"], signal.SIGKILL)
    until(lambda: not alive(us["pid"]))
    check("processes live on after a crash", quiet and alive(quiet), quiet)
    start()
    new = until(lambda: (p := pid_of("test_life_db")) and p != db and p)
    check("after a crash the services are started anew, once", new and until(lambda: not alive(db)), f"{db} {new}")
    r = ask("jobs", "job_wait", {"req": {"sid": once, "timeout_ms": 8000}})
    check("a job of before the crash is not run twice, and says it", "started anew" in json.dumps(r), r)

    pids = [pid_of("test_life_db"), pid_of("test_life_api")]
    os.kill(ask("system", "info")["pid"], signal.SIGTERM)
    check("SIGTERM ends the server", until(lambda: not SOCKET.exists()))
    check("and leaves no process", until(lambda: not any(alive(p) for p in pids if p)), pids)
    start()
    until(lambda: pid_of("test_life_api"))
    pids = [pid_of("test_life_db"), pid_of("test_life_api")]
    w = ask("system", "wipe_all")
    check("wipe takes all away", w.get("ok") and w.get("pids_killed") == 2 and ask("jobs", "service_list") == [] and ask("system", "job_counts")["total"] == 0, w)
    check("and its processes", not any(alive(p) for p in pids))
    print("all good" if not wrong else f"{wrong} wrong")
    sys.exit(wrong > 0)


main()
