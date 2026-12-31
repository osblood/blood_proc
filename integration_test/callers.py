#!/usr/bin/env python3
"""Who asked for a stop: a line in the log for each way in. On `blood_proc`, never on the hero_proc of this Hero. It must run already."""
import json, os, pathlib, subprocess, sys, time

repo = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(repo / "compatibility_test"))
from service import BLOOD, call  # noqa: E402

DOOR = pathlib.Path.home() / "hero/var/sockets/local/blood_proc/rpc.sock"
ROUTER = pathlib.Path.home() / "hero/var/sockets/local/hero_router/rpc.sock"
NAME = "test_callers"
wrong = 0


def ask(domain, method, params=None):
    return call(BLOOD, domain, method, params or {})


def check(what, good, more=""):
    global wrong
    wrong += not good
    print("good " if good else "WRONG", what, "" if good else more)


def asked():
    return [l["content"] for l in ask("logs", "log_find", {"filter": {"src": "proc.asked", "tags": [f"service:{NAME}"], "limit": 1000}})]


def new_lines(do):
    before = asked()
    done = do()
    after = asked()
    for l in before:
        after.remove(l)
    return done, after


def post(method, params, *more, door=DOOR, path=""):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    p = subprocess.Popen(["curl", "-s", "--unix-socket", door, "-X", "POST", f"http://l{path}/api/jobs/rpc", "-H", "content-type: application/json", *more, "-d", body], stdout=subprocess.PIPE)
    return p.pid, json.loads(p.communicate()[0])


def main():
    ask("jobs", "service_set", {"data": {"name": NAME, "status": "stop", "restart": "never", "class": "user", "processes": [{"name": NAME, "script": "exec sleep 600", "interpreter": "bash", "is_process": True}]}})
    try:
        def typed():
            p = subprocess.Popen([repo / "target/hproc", "service", "start", NAME], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            p.communicate()
            return p.pid
        pid, got = new_lines(typed)
        check("a start from the command line", len(got) == 1 and got[0].startswith(f"start {NAME}: asked by `") and f"service start {NAME}` (pid {pid}, in " in got[0] and f"< python3 ({os.getpid()})" in got[0] and got[0].endswith(f"user {os.getuid()}"), got)

        (pid, said), got = new_lines(lambda: post("service_restart", {"sid": NAME}, "-H", "x-test-token: test-word-1234567"))
        check("a restart over HTTP names who called, not us", said.get("result") is True and len(got) == 1 and got[0].startswith(f"restart {NAME}: asked by `curl") and f"(pid {pid}, " in got[0] and got[0].endswith(f"user {os.getuid()}"), (said, got))

        _, got = new_lines(lambda: ask("jobs", "service_status", {"sid": NAME}))
        check("a question is not noted", got == [], got)

        (pid, said), got = new_lines(lambda: post("service_stop", {"sid": NAME}, "-H", "x-hero-peer: someone"))
        check("a refused call stops nothing and is not noted", "error" in said and got == [] and ask("jobs", "service_is_running", {"sid": NAME}) is True, (said, got))

        def by_job():
            sid = ask("jobs", "job_create", {"req": {"spec": {"name": "test_callers_job", "interpreter": "bash", "script": f"{repo}/target/hproc service stop {NAME}; true"}}})
            ask("jobs", "job_wait", {"req": {"sid": sid, "timeout_ms": 20000}})
            return sid
        sid, got = new_lines(by_job)
        check("a stop by a job names the job", len(got) == 1 and got[0].startswith(f"stop {NAME}: ") and "[job " in got[0] and "test_callers_job]" in got[0], (sid, got))
        ask("jobs", "job_delete", {"sid": sid})

        (pid, said), got = new_lines(lambda: post("service_start", {"sid": NAME}, door=ROUTER, path="/local/blood_proc"))
        check("a start through hero_router names who asked it", said.get("result") is True and len(got) == 1 and f"(pid {pid}, " in got[0] and ", through hero_router, user " in got[0], (said, got))

        said = subprocess.run([repo / "target/hproc", "log", "query", "proc.asked"], capture_output=True, text=True).stdout
        check("the command line shows them", f"stop {NAME}: asked by" in said, said[-500:])

        # A stop that cannot find its service was asked for all the same.
        said = ask("jobs", "service_stop", {"sid": "test_callers_none"})
        check("a stop of what is not there still fails", "not found" in json.dumps(said), said)
    finally:
        _, got = new_lines(lambda: ask("jobs", "service_delete", {"sid": NAME}))
        check("a delete is noted", len(got) == 1 and got[0].startswith(f"delete {NAME}: "), got)
        ask("logs", "log_delete", {"filter": {"src": "proc.asked"}})
    print("all good" if not wrong else f"{wrong} WRONG")
    return wrong > 0


if __name__ == "__main__":
    sys.exit(main())
