#!/usr/bin/env python3
"""A whole Hero in a box, with the real apps: whole.py APP... Each is started as a person does it, `APP --start`. Then all that may
sleep has to sleep, the box has to be quiet, and a call through hrouter has to wake each of them. The book: docs/hproc_sleep_specs, Testing."""
import functools, json, os, subprocess, sys, time
import nap
from nap import HOME, SOCKETS, ask, check, until

print = functools.partial(print, flush=True)
AFTER = 12
# Who stays up, whatever happens, and a word of its reason.
STAY = {"hrouter": "", "hfoundry": "listens", "hbuildmaster": "Forge", "hproxy": "front door", "hmycelium": "network", "hmeet": "network"}
OK = "/opt/hero/bin"
# The name of its socket, and a question that only reads.
ASKS = {"hreflex": ("blood_reflex", "check", "check_codes"), "hplanner": ("hero_planner", "project", "project_whoami"), "hbiz": ("blood_business", "business", "business_ping"),
        "hbuilder": ("blood_builder", "session", "ping"), "hcommunicator": ("blood_communicator", "contacts", "contact_list"), "haibroker": ("blood_aibroker", "", ""), "hpub": ("blood_publisher", "books", "collection_list"),
        "hagent": ("blood_agent", "", ""), "hsal": ("blood_system_sal", "system", "system_info"), "hembed": ("blood_embedder", "", ""), "hboard": ("blood_whiteboard", "", ""),
        "hvoice": ("blood_voice", "voice", "voice_list"), "hfreeflow": ("blood_freeflow", "", ""), "hacp": ("blood_acp", "agents", "agent_list"), "hcode": ("blood_code", "", ""), "hdocs": ("blood_doc_generator", "admin", "admin_info"),
        "hlab": ("blood_lab", "", ""), "hdb": ("blood_db", "system", "server_health"), "hindex": ("blood_indexer", "db", "db_list"), "hfinder": ("hfinder", "settings", "settings_get"), "hoffice": ("blood_office", "files", "file_storage_get"),
        "hvector": ("blood_vector", "system", "ping"), "hcad": ("blood_cad", "document", "document_list"), "hphoto": ("blood_photo", "system", "ping"), "hfilm": ("blood_film", "project", "project_list"),
        "hvideo": ("blood_video_director", "", ""), "hmusic": ("blood_music", "song", "song_list")}


def rows():
    return {r["service"]: r for r in ask("rest", "rest_list")}


def busy_ticks():
    f = open("/sys/fs/cgroup/cpu.stat").read().split()
    return int(f[f.index("usage_usec") + 1])


def memory():
    """Of all processes here but this one, in MB: what each has for itself, and its part of what they share."""
    out = {}
    for p in os.listdir("/proc"):
        if p.isdigit() and int(p) != os.getpid():
            try:
                name = open(f"/proc/{p}/comm").read().strip()
                # Its own memory: what it only reads from its program file, the system may take back at any time.
                own = [l for l in open(f"/proc/{p}/smaps_rollup") if l.startswith("Pss_Anon:")][0]
                out[name] = out.get(name, 0) + int(own.split()[1]) / 1024
            except (OSError, IndexError):
                pass
    return out


def times():
    """Processor time of each process so far, in ms."""
    out = {}
    for p in os.listdir("/proc"):
        if p.isdigit() and int(p) != os.getpid():
            try:
                f = open(f"/proc/{p}/stat").read().rpartition(") ")[2].split()
                n = open(f"/proc/{p}/comm").read().strip()
                out[n] = out.get(n, 0) + (int(f[11]) + int(f[12])) * 10
            except OSError:
                pass
    return out


def quiet(seconds):
    a, t = busy_ticks(), time.time()
    time.sleep(seconds)
    return (busy_ticks() - a) / 1e6 / (time.time() - t) * 100


def through_router(service, domain="system", method="ping"):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": {}})
    r = subprocess.run(["curl", "-sS", "-m", "20", "--unix-socket", str(SOCKETS / "hero_router/rpc.sock"), "-H", "Content-Type: application/json", "-d", body, f"http://l/local/{service}/api/{domain}/rpc"], capture_output=True, text=True)
    return r.stdout + r.stderr


def wake(app):
    """One call, and what came back: through hrouter, or a method that nobody has, at its socket."""
    name, domain, method = ASKS[app]
    if method:
        return through_router(name, domain, method)
    return repr(nap.exchange(nap.call_bytes("x"), SOCKETS / name / "rpc_bin.sock"))


def run(*args, seconds=60):
    r = subprocess.run(args, capture_output=True, text=True, timeout=seconds)
    return r.returncode, (r.stdout + r.stderr).strip()


def start_all(apps):
    nap.begin(after=f"{AFTER}s")
    for a in apps:
        code, said = run(f"{OK}/{a}", "--start")
        check(f"{a} starts", code == 0, said[-400:])


def is_answer(said):
    """A result, and no error. The word can stand in the result itself: hreflex lists the codes of its errors."""
    try: return "result" in json.loads(said)
    except (ValueError, TypeError): return False


def whole(apps):
    start_all(apps)
    full = memory()
    print("      all up: " + ", ".join(f"{n} {m:.0f}" for n, m in sorted(full.items(), key=lambda x: -x[1])) + f"; {sum(full.values()):.0f} MB")
    sleepers = [a for a in apps if a not in STAY]
    until(lambda: all(rows()[a]["state"] == "asleep" for a in sleepers), 45, 0.5)
    r = rows()
    for a in apps:
        if a in STAY:
            check(f"{a} stays up", r[a]["state"] == "up" and STAY[a] in json.dumps(r[a]), r[a])
        else:
            check(f"{a} sleeps", r[a]["state"] == "asleep", r[a])
    for a in sleepers:
        jobs = [j for j in ask("jobs", "job_list", {"args": {"limit": 1000}}) if a in json.dumps(j)] if r[a]["state"] == "asleep" else []
        bad = [j for j in jobs if j.get("exit_code") not in (None, 0)]
        check(f"{a} ended well", not bad, bad[:1])
    was = times()
    cpu = quiet(30)
    print("      processor in 30 quiet seconds: " + ", ".join(f"{n} {t - was.get(n, 0)} ms" for n, t in times().items()))
    small = memory()
    print("      at rest: " + ", ".join(f"{n} {m:.0f}" for n, m in sorted(small.items(), key=lambda x: -x[1])) + f"; {sum(small.values()):.0f} MB, {cpu:.2f}% of one processor")
    check("a Hero that nobody uses takes little", cpu < 3, cpu)
    check("nobody woke in that time", all(rows()[a]["state"] == "asleep" for a in sleepers), {a: rows()[a]["state"] for a in sleepers})
    for a in sleepers:
        code, _ = run(f"{OK}/{a}", "--health")
        check(f"{a}: to ask whether it is well wakes nobody", code == 0 and rows()[a]["state"] == "asleep", (code, rows()[a]))
        begun = time.time()
        said = wake(a)
        took = (time.time() - begun) * 1000
        r = rows()[a]
        check(f"{a} wakes for a call and answers", is_answer(said) and r["state"] == "up" and r["wakes"] == 1, (said[:300], r))
        print(f"      {a}: {took:.0f} ms for the call, {r.get('last_wake_ms')} ms of it to wake")
    until(lambda: all(rows()[a]["state"] == "asleep" for a in sleepers), 90, 0.5)
    r = rows()
    for a in sleepers:
        check(f"{a} sleeps again", r[a]["state"] == "asleep", r[a])


def logs(apps):
    """hreflex keeps the log lines of all apps, and sleeps: lines wait at hproc, and many of them wake it."""
    start_all(["hrouter", "hreflex"])
    nap.put()
    assert nap.up(), "the test service does not start"
    check("hreflex sleeps, though lines came", until(lambda: rows()["hreflex"]["state"] == "asleep", 90, 0.5), rows()["hreflex"])
    woken = rows()["hreflex"]["wakes"]
    job = lambda n, text: ask("jobs", "job_create", {"req": {"spec": {"name": f"test_lines_{n}", "script": text, "interpreter": "bash"}}})
    job(1, "echo one line for the log")
    time.sleep(8)
    check("a line does not wake it", rows()["hreflex"]["state"] == "asleep", rows()["hreflex"])
    job(2, "for i in $(seq 400); do echo line $i; sleep 0.02; done")
    check("many lines do", until(lambda: rows()["hreflex"]["wakes"] > woken, 60, 0.5), rows()["hreflex"])
    def found():
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "log_find", "params": {"query": {"src": "proc.job.test_lines_1", "limit": 10}}})
        r = subprocess.run(["curl", "-sS", "--unix-socket", str(SOCKETS / "hero_router/rpc.sock"), "-H", "Content-Type: application/json", "-d", body, "http://l/local/blood_reflex/api/logging/rpc"], capture_output=True, text=True)
        said.append(r.stdout + r.stderr)
        return "one line for the log" in r.stdout
    said = []
    check("the line that waited is in the log", until(found, 15, 0.5), said[-1:])


if __name__ == "__main__":
    what, apps = sys.argv[1], sys.argv[2:]
    try:
        globals()[what](apps)
    except Exception as e:
        import traceback
        traceback.print_exc()
        check(f"{what} ends", False, repr(e))
    if nap.wrong:
        print("---- the end of the log of hproc")
        print("\n".join((HOME / "hproc.log").read_text().splitlines()[-60:]))
    sys.exit(1 if nap.wrong else 0)
