#!/usr/bin/env python3
"""Services at both: start, stop, dependents, conflicts, handover, health and what the calls about them say. Each side has its own
names, as two services cannot have one socket. The calls that touch all services at once are left out: they would touch this Hero."""
import json, os, sys, time
from service import BLOOD, RUST, both, call, plain, same
import service

ENDS = {RUST: "r", BLOOD: "b"}
# Binds the socket its argument names, with the ending that a handover asks for, and says when it stops.
SERVE = r"""import os, signal, socket, sys, time
p = sys.argv[1] + os.environ.get("HERO_SOCKET_SUFFIX", "")
time.sleep(float(sys.argv[2]) if len(sys.argv) > 2 else 0)
if os.path.exists(p): os.remove(p)
os.makedirs(os.path.dirname(p), exist_ok=True)
s = socket.socket(socket.AF_UNIX); s.bind(p); s.listen(8); print("listens", flush=True)
while True:
    c, _ = s.accept()
    try: c.sendall(str(os.getpid()).encode())
    except OSError: pass
    c.close()
"""
sockets = os.environ.get("PATH_SOCKETS") or os.path.expanduser("~/hero/var/sockets")


class Side:
    """One of the two, with its own names for the services of a case."""
    def __init__(self, s, case):
        self.s, self.case, self.made = s, case, []

    def name(self, n):
        return f"test_{ENDS[self.s]}_{self.case}_{n}"

    def path(self, n):
        return f"{sockets}/local/{self.name(n)}/rpc.sock"

    def add(self, n, script="exec sleep 300", start=False, interpreter="bash", process=None, **more):
        for k in ("dependency_names", "after", "wants", "conflicts"):
            if k in more:
                more[k] = [self.name(x) for x in more[k]]
        p = {"name": self.name(n), "script": script, "interpreter": interpreter, "is_process": True, "stop_timeout_ms": 3000, **(process or {})}
        data = {"name": self.name(n), "processes": [p], "status": "start", "restart": "on-failure", "class": "user", **more}
        self.made.append(n)
        return self.ask("service_set", {"data": data}) if not start else [self.ask("service_set", {"data": data}), self.start(n)]

    def listens(self, n, wait=0, **more):
        import base64
        code = base64.b64encode(SERVE.encode()).decode()
        return self.add(n, f"exec python3 -c \"$(echo {code} | base64 -d)\" {self.path(n)} {wait}", sockets=["rpc.sock"], **more)

    def ask(self, method, params):
        return call(self.s, "jobs", method, params)

    def start(self, n): return self.ask("service_start", {"sid": self.name(n)})
    def stop(self, n): return self.ask("service_stop", {"sid": self.name(n)})
    def state(self, n): return self.ask("service_status", {"sid": self.name(n)})

    def states(self, *names):
        return {n: self.state(n) for n in names}

    def until(self, n, *states, most=25):
        end = time.time() + most
        while time.time() < end:
            if self.state(n).get("state") in states:
                break
            time.sleep(0.1)
        return self.state(n)

    def pid(self, n):
        l = self.ask("service_children", {"sid": self.name(n)})
        return l[0]["pid"] if l and isinstance(l, list) else None

    def done(self):
        for n in reversed(self.made):
            self.ask("service_stop", {"sid": self.name(n)})
        for n in reversed(self.made):
            self.ask("service_delete", {"sid": self.name(n)})


def case(work):
    """The same work at both, and what it made is deleted, also when it breaks."""
    def one(s):
        x = Side(s, work.__name__)
        try:
            out = work(x)
        finally:
            x.done()
        text = json.dumps(plain(out)).replace(f"test_{ENDS[s]}_", "test_")
        return json.loads(text)
    return both(one)


def life(x):
    out = [x.add("a", "echo hello; exec sleep 300", description="one"), x.state("a"), x.start("a"), x.state("a"), x.ask("service_is_running", {"sid": x.name("a")})]
    full = x.ask("service_status_full", {"sid": x.name("a")})
    for j in full.get("jobs", []):
        j["job"]["sid"] = j["stat"] = j["job"].pop("flow", None)
    for j in full.get("job_builds") or []:
        j["job"] = ""
    # When the program is looked at is a matter of seconds, and Rust does it for less processes.
    for k in ("job_builds", "build_state"):
        full.pop(k, None)
    out += [full, [c["name"] for c in x.ask("service_children", {"sid": x.name("a")})], x.ask("service_logs", {"req": {"sid": x.name("a"), "lines": 5}})]
    out += [len(x.ask("service_process_list", {"req": {"sid": x.name("a")}})), x.stop("a"), x.state("a"), x.ask("service_get", {"sid": x.name("a")})["status"], x.start("a"), x.state("a")["state"]]
    out += [x.ask("service_kill", {"sid": x.name("a")}), x.state("a")["state"], x.ask("service_kill", {"sid": "test_none"})]
    return out


def unknown(x):
    x.add("database")
    gone = {"sid": "test_nothing_at_all"}
    out = [x.ask(m, gone) for m in ("service_start", "service_stop", "service_restart", "service_status", "service_status_full", "service_is_running", "service_children", "service_why_blocked", "service_stats", "service_running_dependents")]
    return out + [x.ask("service_status", {"sid": x.name("data")}), x.ask("service_set_status", {"req": {"sid": "test_nothing_at_all", "status": "start"}}), x.ask("service_logs", {"req": gone})]


def dependents(x):
    x.add("db"); x.add("api", dependency_names=["db"]); x.add("web", dependency_names=["api"]); x.add("lone")
    names = ("db", "api", "web", "lone")
    out = [x.start("web"), x.states(*names), x.ask("service_running_dependents", {"sid": x.name("db")}), x.ask("service_why_blocked", {"sid": x.name("web")})]
    out += [x.stop("db"), x.states(*names), x.ask("service_get", {"sid": x.name("web")})["status"], x.ask("service_why_blocked", {"sid": x.name("web")}), x.start("db"), x.states(*names)]
    before = [x.pid(n) for n in names[:3]]
    out += [x.ask("service_restart", {"sid": x.name("db")}), x.states(*names), [a != b for a, b in zip(before, [x.pid(n) for n in names[:3]])]]
    out += [x.ask("service_stop_one", {"sid": x.name("db")}), x.states(*names), x.start("api"), x.states(*names)]
    return out


def fails(x):
    x.add("bad", "echo 'ERROR: no config' >&2; exit 3")
    x.add("needs", dependency_names=["bad"])
    return [x.start("bad"), x.state("bad"), x.start("needs"), x.state("needs"), x.add("empty", processes=[]), x.start("empty")]


def retries(x):
    policy = {"max_attempts": 3, "delay_ms": 1500, "backoff": False, "stability_period_ms": 30000, "start_timeout_ms": 1000}
    x.add("crash", "sleep 0.2; exit 4", process={"retry_policy": policy})
    first = x.start("crash")
    return [first, x.until("crash", "retrying"), x.until("crash", "failed"), x.add("vital", "exit 1", critical=True), x.start("vital"), x.until("vital", "failed")]


def conflicts(x):
    x.add("one"); x.add("two", conflicts=["one"]); x.add("self", conflicts=["self"]); x.add("mad", conflicts=["one"], dependency_names=["one"])
    return [x.start("one"), x.ask("service_why_blocked", {"sid": x.name("two")}), x.start("two"), x.states("one", "two"), x.start("self"), x.start("mad")]


def wants(x):
    x.add("side"); x.add("main", wants=["side", "nobody"])
    return [x.start("main"), x.until("side", "running"), x.state("main")]


def sockets_(x):
    x.listens("srv", 1); x.add("user", dependency_names=["srv"])
    out = [x.start("user"), x.states("srv", "user"), os.path.exists(x.path("srv"))]
    return out + [x.stop("srv"), x.states("srv", "user"), x.ask("service_delete", {"sid": x.name("srv")}), os.path.exists(os.path.dirname(x.path("srv")))]


def handover(x):
    x.listens("srv", handover=True); x.listens("plain")
    out = [x.start("srv"), x.start("plain")]
    one, two = x.pid("srv"), x.pid("plain")
    out += [x.ask("service_restart_handover", {"sid": x.name("srv")}), x.ask("service_restart_handover", {"sid": x.name("plain")}), x.states("srv", "plain")]
    return out + [x.pid("srv") != one, x.pid("plain") != two, os.path.exists(x.path("srv")), os.path.exists(x.path("srv") + ".next")]


def probed(x):
    probe = {"kind": "open_rpc_socket", "endpoint": x.path("srv"), "interval_ms": 1000, "timeout_ms": 500, "consecutive_failures_to_red": 2, "start_period_ms": 1000}
    x.listens("srv", probes=[probe]); x.add("deaf", probes=[{**probe, "endpoint": "/nowhere/x.sock"}])
    x.add("user", dependency_names=["srv"])
    out = [x.start("user"), x.states("srv", "user"), x.start("deaf")]
    time.sleep(1)
    end = time.time() + 40
    while time.time() < end and "health probe" not in json.dumps(x.ask("service_status_full", {"sid": x.name("deaf")})) + json.dumps(x.ask("job_find", {"filter": {"service_sid": {"op": "eq", "value": x.name("deaf")}}})):
        time.sleep(0.3)
    end_ = x.until("deaf", "failed")
    return out + [end_["state"], "health probe failed 2x in a row (process is running but not answering)" in end_["error"], end_["error"][:30]]


def submits(x):
    n = x.name("quick"); x.made.append("quick")
    p = {"name": n, "script": "exec sleep 300", "interpreter": "bash", "is_process": True}
    s = {"name": n, "processes": [p], "status": "start", "restart": "on-failure", "class": "user"}
    out = [x.ask("service_quick_submit", {"service": s}), x.ask("service_wait", {"req": {"sid": n, "timeout_ms": 8000}}), x.ask("service_set_status", {"req": {"sid": n, "status": "ignore"}}), x.ask("service_get", {"sid": n})["status"]]
    return out + [x.ask("service_quick_submit", {"service": {**s, "name": ""}}), x.ask("service_quick_submit", {"service": {**s, "processes": [{**p, "is_process": False}]}})]


CASES = {f.__name__.strip("_"): f for f in (life, unknown, dependents, fails, retries, conflicts, wants, sockets_, handover, probed, submits)}

if __name__ == "__main__":
    sys.exit(service.cases({n: (lambda f=f: case(f)) for n, f in CASES.items()}, sys.argv[1:]))
