#!/usr/bin/env python3
"""Runs, filters, schedules and rows at both services. Never a method that cleans up: that would take real rows of this Hero."""
import sys, time
from service import BLOOD, both, call, plain, same
import service


def spec(name, script="true", **more):
    return {"name": f"test_{name}", "script": script, "interpreter": "bash", **more}


def until_over(s, sid, most=15):
    end = time.time() + most
    while time.time() < end:
        r = call(s, "jobs", "run_status", {"sid": sid})
        if r.get("state") in ("succeeded", "failed", "cancelled"):
            break
        time.sleep(0.1)
    return r


def run(jobs, act=None, **more):
    """Submits a run, does `act`, waits for its end, and gives what can be asked about it."""
    def work(s):
        sid = call(s, "jobs", "run_quick_submit", {"spec": {"name": "test_run", "jobs": jobs, **more}})
        if isinstance(sid, dict):
            return plain(sid)
        said = act(s, sid) if act else None
        end = until_over(s, sid)
        sids = [sid] + [j["job"]["sid"] for j in end.get("jobs", [])] + call(s, "jobs", "run_get", {"sid": sid}).get("job_sequence", [])
        ask = [call(s, "jobs", m, {"sid": sid}) for m in ("run_get", "run_stats", "run_jobs", "run_export_prompt")]
        ask[3] = "\n".join(l[10:] if l[2:3] == ":" else l for l in str(ask[3]).split("\n"))
        ask.append(sorted(call(s, "jobs", "run_logs", {"req": {"sid": sid, "lines": 20}})))
        ask.append(call(s, "jobs", "run_admin_url", {"req": {"sid": sid, "base_url": "http://x/"}}))
        out = plain([said, end, ask, call(s, "jobs", "run_delete", {"sid": sid}), call(s, "jobs", "run_exists", {"sid": sid})], sids)
        return out
    return both(work)


def wait_running(s, sid):
    for _ in range(50):
        r = call(s, "jobs", "run_status", {"sid": sid})
        if any(j["job"]["status"] == "running" for j in r["jobs"]):
            return r
        time.sleep(0.1)


def stop(s, sid):
    wait_running(s, sid)
    return call(s, "jobs", "run_stop", {"sid": sid})


def job_ref(method):
    def act(s, sid):
        r = wait_running(s, sid)
        return call(s, "jobs", method, {"req": {"sid": sid, "job_sid": r["jobs"][0]["job"]["sid"]}})
    return act


def add(s, sid):
    a = call(s, "jobs", "run_job_add", {"req": {"sid": sid, "spec": spec("added", "echo added {{x}}"), "inputs": '{"x": 5}'}})
    call(s, "jobs", "job_wait", {"req": {"sid": a, "timeout_ms": 20000}})
    return plain([a, call(s, "jobs", "run_job_info", {"req": {"sid": sid, "job_sid": a}})], [a])


def again(s, sid):
    until_over(s, sid)
    return len(call(s, "jobs", "run_retry_failed", {"sid": sid}))


def start_again(s, sid):
    until_over(s, sid)
    return call(s, "jobs", "run_start", {"sid": sid})


need = lambda name, kind="requires": [{"job": f"test_{name}", "dep_type": kind}]


def filters():
    def work(s):
        made = [call(s, "jobs", "job_create", {"req": {"spec": spec(n, c, tags=t)}}) for n, c, t in [("f_one", "true", ["test_x"]), ("f_two", "exit 3", ["test_x", "test_y%"]), ("f_three", "true", ["test_z"])]]
        for sid in made:
            call(s, "jobs", "job_wait", {"req": {"sid": sid}})
        name = lambda x: sorted(j.get("name") or j["job"]["name"] for j in x) if isinstance(x, list) else x
        out = []
        for f in [{"tags": ["test_x"]}, {"tags": ["test_y%"]}, {"tags": ["test_x", "test_z"]}, {"name_contains": "TEST_F_"}, {"name": "test_f_one", "phase": "succeeded"}, {"tags": ["test_x"], "phase": "failed"}, {"tags": ["test_x"], "limit": 1},
                  {"tags": ["test_x"], "offset": 1}, {"tags": ["test_x"], "owner": "service"}, {"tags": ["test_x"], "owner": "standalone"}, {"tags": ["test_x"], "archived_only": True}, {"run_sid": "zzzz"}, {"run_sid": "!!"}]:
            out.append([f, name(call(s, "jobs", "job_query", {"filter": f})), name(call(s, "jobs", "job_query_info", {"filter": f})), call(s, "jobs", "job_query_count", {"filter": f})])
        out.append([call(s, "jobs", m, {"filter": f}) for m in ("job_stop_matching", "job_delete_matching") for f in ({}, {"limit": 5}, {"owner": "service", "tags": ["test_x"]}, {"service_sid": "test_no"})])
        out.append(len(call(s, "jobs", "job_find", {"params": {"name": {"op": "eq", "value": "test_f_one"}}})))
        out.append(call(s, "jobs", "job_page", {"req": {"limit": 5000}}))
        out.append([call(s, "jobs", m, {"sid": made[0]}) for m in ("job_why_waiting", "job_get", "job_exists")])
        g = call(s, "jobs", "job_graph_for", {"req": {"sid": made[0]}})
        out.append(g)
        out.append(call(s, "jobs", "job_set", {"data": {"sid": made[0], "name": "test_other", "status": "succeeded", "step": "at", "steps_done": 2, "steps_total": 5, "tags": ["test_x"]}}))
        out.append(call(s, "jobs", "job_get", {"sid": made[0]}))
        out.append(call(s, "jobs", "job_delete_matching", {"filter": {"name_contains": "test_f_", "tags": ["test_x"]}}))
        out.append([call(s, "jobs", "job_delete", {"sid": x}) for x in made])
        return plain(out, made)
    return both(work)


def restarted():
    def work(s):
        sid = call(s, "jobs", "job_create", {"req": {"spec": spec("again", "echo hello")}})
        call(s, "jobs", "job_wait", {"req": {"sid": sid}})
        said = call(s, "jobs", "job_restart", {"sid": sid})
        end = call(s, "jobs", "job_wait", {"req": {"sid": sid}})
        out = plain([said, end, call(s, "jobs", "job_logs", {"req": {"sid": sid}})], [sid])
        call(s, "jobs", "job_delete", {"sid": sid})
        return out
    return both(work)


def waits():
    def work(s):
        sid = call(s, "jobs", "job_create", {"req": {"spec": spec("later"), "run_at": int(time.time()) + 3600}})
        out = plain([call(s, "jobs", "job_why_waiting", {"sid": sid}), call(s, "jobs", "job_stop", {"sid": sid}), call(s, "jobs", "job_why_waiting", {"sid": sid})], [sid])
        call(s, "jobs", "job_delete", {"sid": sid})
        return out
    return both(work)


def schedules():
    def work(s):
        put = lambda name, **p: call(s, "jobs", "schedule_set", {"data": {"name": name, "job": spec("x", "echo tick"), "enabled": p.pop("enabled", True), "policy": p, "tags": ["test_t"]}})
        out = [put("test_sched", interval_ms=1000), put("test_cron", cron="0 0 1 1 *", enabled=False), put("test_none"), put("", cron="* * * * *")]
        out.append("invalid cron" in str(put("test_bad", cron="99 * * * *")))
        out.append(put("test_bad", cron="* *"))
        time.sleep(3.6)
        out.append(call(s, "jobs", "schedule_disable", {"sid": "test_sched"}))
        ran = call(s, "jobs", "job_query", {"filter": {"name": "test_sched"}})
        out.append([3 <= len(ran) <= 5, ran[0]["status"], ran[0]["tags"]])
        t = call(s, "jobs", "schedule_trigger_job", {"sid": "test_cron"})
        out.append(call(s, "jobs", "job_wait", {"req": {"sid": t}}))
        got = call(s, "jobs", "schedule_get", {"sid": "test_cron"})
        out.append({**got, "last_run": "last_run" in got})
        out.append([call(s, "jobs", "schedule_next", {"req": {"sid": x, "count": 3}}) for x in ("test_cron", "test_sched", "test_nope")])
        out.append([call(s, "jobs", "schedule_enable", {"sid": x}) for x in ("test_none", "", "test_cron")])
        out.append(call(s, "jobs", "schedule_next", {"req": {"sid": "test_cron", "count": 3}}))
        out.append(call(s, "jobs", "schedule_find", {"params": {"name": {"op": "eq", "value": "test_cron"}}}))
        out.append([call(s, "jobs", "schedule_delete", {"sid": x}) for x in ("test_sched", "test_cron", "test_none", "test_cron")])
        call(s, "jobs", "job_delete_matching", {"filter": {"name": "test_sched"}})
        call(s, "jobs", "job_delete_matching", {"filter": {"name": "test_cron"}})
        return plain(out, [t])
    return both(work)


def cron(line):
    def work(s):
        r = call(s, "jobs", "cron_check", {"req": {"cron": line, "count": 4}})
        return [r["valid"], r["normalized"], r["next"], bool(r["error"])]
    return both(work)


def services():
    def work(s):
        p = {"name": "test_svc", "script": "sleep 60", "interpreter": "bash", "is_process": True}
        put = lambda **d: call(s, "jobs", "service_set", {"data": {"name": "test_svc", "status": "stop", "restart": "never", "class": "user", "processes": [p], **d}})
        out = [put(), call(s, "jobs", "service_get", {"sid": "test_svc"}), put(name=""), put(name="test_svc_b", dependency_names=["test_svc"]), put(dependency_names=["test_no1", "test_no2"]), put(dependency_names=["test_svc"]),
               put(processes=[p, p]), put(processes=[{**p, "is_process": False}]), put(processes=[{**p, "name": ""}]), put(processes=[{**p, "script": ""}]), put(sources=[{"repo": "a"}, {"repo": "b"}]),
               put(description="more", sockets=["rpc.sock"], ipv4_ports=[1234], critical=True, tags=["t"], after=["x"], probes=[]), call(s, "jobs", "service_get", {"sid": "test_svc"}),
               call(s, "jobs", "service_get", {"sid": "test_svcc"}), call(s, "jobs", "service_exists", {"sid": "test_svc"}), call(s, "jobs", "service_find", {"params": {"name": {"op": "eq", "value": "test_svc"}}}),
               call(s, "jobs", "service_delete", {"sid": "test_svc"}), call(s, "jobs", "service_exists", {"sid": "test_svc_b"}), call(s, "jobs", "service_delete", {"sid": "test_svc"})]
        return plain(out)
    return both(work)


CASES = {
    "run: one after the other": lambda: run([spec("a", "echo a"), spec("b", "echo b", depends_on=need("a"))]),
    "run: a failure cancels what needs it": lambda: run([spec("a", "exit 4"), spec("b", "echo b", depends_on=need("a")), spec("c", "echo c", depends_on=need("a", "after"))]),
    "run: at most one at once": lambda: run([spec(x, f"echo {x}; sleep 0.2") for x in "abc"], max_concurrency=1),
    "run: inputs and secrets": lambda: run([spec("a", "echo {{w}} TOKEN=abcdefgh; echo $MY_TOKEN", env={"MY_TOKEN": "hush-hush"})], inputs='{"w":"hello-you"}'),
    "run: stop": lambda: run([spec("a", "sleep 60"), spec("b", "true", depends_on=need("a"))], stop),
    "run: kill a job": lambda: run([spec("a", "sleep 60")], job_ref("run_job_kill")),
    "run: stop a job": lambda: run([spec("a", "sleep 60"), spec("b", "true")], job_ref("run_job_stop")),
    "run: add a job": lambda: run([spec("a", "sleep 2")], add),
    "run: retry what failed": lambda: run([spec("a", "exit 2"), spec("b", "true")], again),
    "run: start again": lambda: run([spec("a", "echo x")], start_again),
    "run: clean up when good": lambda: run([spec("a", "true")], cleanup_on_success=True, archive_on_finish=True),
    "run: bad": lambda: [[run(j, **m)[i] for j, m in [([spec("a"), spec("a")], {}), ([{**spec("a"), "name": ""}], {}), ([spec("a")], {"max_concurrency": 101}), ([spec("a")], {"service_sid": "x"}), ([spec("a", "")], {}), ([], {"name": ""})]] for i in (0, 1)],
    "run: not there": lambda: both(lambda s: [call(s, "jobs", m, {"sid": "test_nope"}) for m in ("run_status", "run_stop", "run_start", "run_stats", "run_get")]),
    "filters": filters, "restart": restarted, "why waiting": waits, "schedules": schedules, "services": services,
    **{f"cron {l}": (lambda l=l: cron(l)) for l in ["*/7 3 * * 1-5", "0 0 * * 0", "0 12 1 */2 7", "30 5 4 1 1 *", "0 0 0 29 2 * *", "0 0 * * mon", "5/20 * * * *", "0 0 * * 5-7", "a b c d e", "* * *", "0 0 32 * *"]},
}

if __name__ == "__main__":
    sys.exit(service.cases(CASES, sys.argv[1:]))
