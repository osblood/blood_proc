#!/usr/bin/env python3
"""Single jobs at both services: how they run, end, are tried again and are stopped."""
import sys, time
from service import BLOOD, RUST, both, call, plain, same
import service


def spec(name, script, **more):
    return {"name": f"test_{name}", "script": script, "interpreter": "bash", **more}


def run(req, wait=20000):
    """Makes the job, waits for its end, and gives all that can be asked about it."""
    def work(s):
        sid = call(s, "jobs", "job_create", {"req": req})
        if isinstance(sid, dict):
            return plain(sid)
        end = call(s, "jobs", "job_wait", {"req": {"sid": sid, "timeout_ms": wait}})
        # Two pipes: which one is read first is chance, in both programs.
        lines = sorted(call(s, "jobs", "job_logs", {"req": {"sid": sid}}), key=lambda l: l["stream"])
        out = plain([end, lines, call(s, "jobs", "job_info", {"sid": sid})], [sid])
        call(s, "jobs", "job_delete", {"sid": sid})
        return out
    return both(work)


def stopped(req, most=1.0):
    """The same, but it is stopped while it runs. `most`: so many seconds the stop may take."""
    def work(s):
        sid = call(s, "jobs", "job_create", {"req": req})
        time.sleep(1)
        t = time.time()
        said = call(s, "jobs", "job_stop", {"sid": sid})
        in_time = time.time() - t <= most
        time.sleep(0.7)
        out = plain([said, in_time, call(s, "jobs", "job_info", {"sid": sid})], [sid])
        call(s, "jobs", "job_delete", {"sid": sid})
        return out
    return both(work)


retry = {"max_attempts": 3, "delay_ms": 300, "backoff": True}
CASES = {
    "one that succeeds": lambda: run({"spec": spec("ok", "echo one; echo two >&2")}),
    "exit code and cause": lambda: run({"spec": spec("fail", "echo first >&2; echo 'ERROR the cause' >&2; echo last >&2; exit 7")}),
    "no output": lambda: run({"spec": spec("quiet", "exit 1")}),
    "killed by a signal": lambda: run({"spec": spec("signal", "kill -9 $$")}),
    "retries, then fails": lambda: run({"spec": spec("retry", "echo try; exit 2", retry_policy=retry)}),
    "retry of the call": lambda: run({"spec": spec("retry2", "exit 2"), "retry": 2}),
    "runs out of time": lambda: run({"spec": spec("slow", "echo begin; sleep 30", timeout_ms=700)}),
    "runs out of time and does not listen": lambda: run({"spec": spec("deaf", "trap '' TERM; echo begin; while true; do sleep 1; done", timeout_ms=700)}),
    "inputs": lambda: run({"spec": spec("inputs", "echo {{a}} {{b.c}} {{no}} $HERO_INPUT_A", env={"X": "{{a}}"}), "inputs": '{"a":"x y","b":{"c":[1,2]}}'}),
    "python": lambda: run({"spec": spec("py", "import sys; print('py', 1+1); print('e', file=sys.stderr)", interpreter="python3")}),
    "exec": lambda: run({"spec": spec("exec", "/bin/echo 'a b' c\\ d", interpreter="exec")}),
    "a program that is not there": lambda: run({"spec": spec("none", "/no/such/program", interpreter="exec")}),
    "a folder that is not there": lambda: run({"spec": spec("nodir", "true", dir="/no/such/folder")}),
    "no line end, bytes, carriage returns": lambda: run({"spec": spec("bytes", r"printf 'a\r\nb\tc\n\xff\xfe\n\nend'")}),
    "colours and levels": lambda: run({"spec": spec("colour", r"printf '\033[31mERROR\033[0m red\nWARN w\n' >&2; exit 1")}),
    "a child holds the output": lambda: run({"spec": spec("child", "sleep 6 & echo parent")}),
    "bad: no name": lambda: run({"spec": {**spec("x", "true"), "name": " "}}),
    "bad: no script": lambda: run({"spec": spec("x", "")}),
    "bad: inputs": lambda: run({"spec": spec("x", "true"), "inputs": "[1]"}),
    "bad: many": lambda: run({"spec": spec("x", "true", singleton=True, tty=True, target={"kind": "ssh", "host": "a@b"})}),
    "not there": lambda: both(lambda s: plain([call(s, "jobs", m, {"sid": "zzzz"}) for m in ("job_info", "job_stop", "job_is_running")])),
    "no sid": lambda: both(lambda s: plain(call(s, "jobs", "job_info", {"sid": "!!"}))),
    "stop": lambda: stopped({"spec": spec("stop", "sleep 60")}),
    "stop one that does not listen": lambda: stopped({"spec": spec("stopdeaf", "trap '' TERM; while true; do sleep 1; done", stop_timeout_ms=1500)}, 2.5),
    "stop by another signal": lambda: stopped({"spec": spec("stopint", "trap 'echo int; exit 0' INT; while true; do sleep 0.1; done", stop_signal="SIGINT")}),
}

if __name__ == "__main__":
    sys.exit(service.cases(CASES, sys.argv[1:]))
