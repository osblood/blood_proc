#!/usr/bin/env python3
"""hero_proc in Rust beside ours: the same calls, the same rows, each in a container of its own without a network, one at a
time on the same processors, in the order A B B A. Writes target/performance.json; about two minutes. First: make release.
The way in is hero_router, the same one for both: a call through it costs both the same, so look at the processor time too."""
import json, os, pathlib, statistics, subprocess, sys, time

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent.parent
BIN = pathlib.Path(os.environ.get("PATH_BIN", pathlib.Path.home() / "hero/bin"))
RUST = pathlib.Path(os.environ.get("RUST_HERO_PROC", pathlib.Path.home() / "hero/var/hero_proc_rust/hero_proc"))
IMAGE = "localhost/test_communicator_box:1"
SECONDS = float(os.environ.get("SECONDS_EACH", "2"))
PROC, ROUTER, LOAD = "2,3,10,11", "5,7,13,15", "6,14"
SERVICES, JOBS, LINES = 30, 500, 100000
S = "$HOME/hero/var/sockets/local/hero_router/rpc.sock"

# name, connections, domain, method, params, what a good answer has, and for a pair the second call
CASES = [
    ("ping", 1, "system", "ping", {}, "true", None),
    ("ping", 32, "system", "ping", {}, "true", None),
    ("one job", 8, "jobs", "job_info", {"sid": "$JOB"}, "test_done", None),
    ("list 100 jobs", 8, "jobs", "job_query_info", {"filter": {"limit": 100}}, "test_", None),
    ("state of 30 services", 8, "jobs", "service_status_all", {}, "test_s29", None),
    ("write a log line", 8, "logs", "log_insert", {"entry": {"src": "test.perf", "level": "info", "epoch": 1798600000, "content": "a line of the performance test", "tags": []}}, "result", None),
    ("find 100 log lines", 8, "logs", "log_find", {"filter": {"src": "test.lines", "limit": 100}}, "line", None),
    ("a job, start to end", 1, "jobs", "job_create", {"req": {"spec": {"name": "test_quick", "script": "true", "interpreter": "sh"}}}, "succeeded", ("job_wait", {"req": {"sid": "@", "timeout_ms": 20000}})),
    ("a job, start to end", 16, "jobs", "job_create", {"req": {"spec": {"name": "test_quick", "script": "true", "interpreter": "sh"}}}, "succeeded", ("job_wait", {"req": {"sid": "@", "timeout_ms": 20000}})),
]


class Box:
    def __init__(self, who, program, env=""):
        self.env, self.who, self.name, self.start = env, who, f"test_blood_proc_perf_{who}", {}
        subprocess.run(["podman", "rm", "-f", "-t", "0", self.name], capture_output=True)
        folder = REPO / "target/performance" / who
        folder.mkdir(parents=True, exist_ok=True)
        for name, file in (("hero_proc", program), ("hero_router", BIN / "hrouter"), ("load", REPO / "target/performance/load")):
            subprocess.run(["cp", str(file), str(folder / name)], check=True)
        self.start["program_mb"] = round((folder / "hero_proc").stat().st_size / 1e6, 1)
        subprocess.run(["podman", "run", "-d", "--rm", "--name", self.name, "--network", "none", "--memory", "4g", "-v", f"{folder}:/opt/box:ro", "--user", "hero", IMAGE, "sleep", "1200"], check=True, capture_output=True)

    def sh(self, script, ok=True, timeout=120):
        r = subprocess.run(["podman", "exec", self.name, "bash", "-c", "export PATH=/opt/box:$PATH; cd; " + script], capture_output=True, text=True, timeout=timeout)
        if ok and r.returncode:
            raise SystemExit(f"{self.who}: {script}\n{r.stdout}{r.stderr}")
        return r.stdout.strip()

    def call(self, domain, method, params):
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).replace("'", "'\\''")
        out = self.sh(f"curl -sS -m 60 --unix-socket {S} http://x/local/hero_proc/api/{domain}/rpc -H 'content-type: application/json' --data-binary '{body}'")
        answer = json.loads(out)
        if "result" not in answer:
            raise SystemExit(f"{self.who}: {method}: {out[:300]}")
        return answer["result"]

    def ticks(self):
        """Processor time of the supervisor alone, not of its jobs, in ms."""
        f = self.sh(f"cat /proc/{self.pid}/stat").rsplit(")", 1)[1].split()
        return (int(f[11]) + int(f[12])) * 10

    def memory(self):
        s = self.sh(f"cat /proc/{self.pid}/smaps_rollup /proc/{self.pid}/status")
        kb = lambda k: int(s.split(k + ":", 1)[1].split()[0])
        return {"own_mb": round(kb("Private_Dirty") / 1024, 1), "total_mb": round(kb("Rss") / 1024, 1)}

    def fill(self):
        """Until it answers, then the rows that the calls read."""
        self.start["start_ms"] = float(self.sh(
            f"T=$(date +%s%N); {self.env} setsid taskset -c {PROC} hero_proc --server > proc.log 2>&1 < /dev/null & "
            "T=$(date +%s%N); until test -S ~/hero/var/sockets/local/hero_proc/rpc_bin.sock; do sleep 0.002; done; echo $(( ($(date +%s%N) - T) / 1000000 ))"))
        self.sh("until hero_proc system ping > /dev/null 2>&1; do sleep 0.05; done")
        self.pid = self.sh("pgrep -o -f 'hero_proc --server'")
        self.start["empty"] = self.memory()
        self.sh(f"hero_proc -q service add hero_router && hero_proc -q service add-job hero_router hero_router --exec 'exec taskset -c {ROUTER} /opt/box/hero_router --server' --restart always && hero_proc -q service start hero_router")
        self.sh(f"until curl -s -m 2 --unix-socket {S} http://x/health > /dev/null; do sleep 0.05; done; sleep 1")
        for i in range(SERVICES):
            self.sh(f"hero_proc -q service add test_s{i} && hero_proc -q service add-job test_s{i} test_s{i} --exec 'exec sleep 9999' && hero_proc -q service start test_s{i}")
        self.sh(f"seq {JOBS} | xargs -P 8 -I{{}} curl -sS -m 60 -o /dev/null --unix-socket {S} http://x/local/hero_proc/api/jobs/rpc -H 'content-type: application/json' --data-binary '" + json.dumps({"jsonrpc": "2.0", "id": 1, "method": "job_create", "params": {"req": {"spec": {"name": "test_done", "script": "echo done", "interpreter": "sh"}}}}) + "'")
        end = time.time() + 60
        while self.call("jobs", "job_query_count", {"filter": {"name": "test_done", "phase": "succeeded"}}) < JOBS:
            if time.time() > end:
                raise SystemExit(f"{self.who}: the {JOBS} jobs do not end")
            time.sleep(0.3)
        for part in range(0, 2000, 500):
            self.call("logs", "log_insert_batch", {"entries": [{"src": "test.lines", "level": "info", "epoch": 1798600000, "content": f"line {i}", "tags": []} for i in range(part, part + 500)]})

    def measure(self, case):
        name, conns, domain, method, params, want, then = case
        # A job of now: both take the oldest away when there are more than 2,000.
        job = self.call("jobs", "job_create", {"req": {"spec": {"name": "test_done", "script": "echo done", "interpreter": "sh"}}}) if "$JOB" in str(params) else ""
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).replace("$JOB", job)
        path = f"/local/hero_proc/api/{domain}/rpc"
        env = f"WANT='{want}' "
        if then:
            env += f"THEN_PATH={path} THEN_BODY='" + json.dumps({"jsonrpc": "2.0", "id": 2, "method": then[0], "params": then[1]}) + "' "
        before = self.ticks()
        r = json.loads(self.sh(f"{env} taskset -c {LOAD} load {S} {path} '{body}' {conns} {SECONDS} 2>load.err || true"))
        cpu = self.ticks() - before
        # The half second of warming up is in the processor time, not in the count.
        done = (r["good"] + r["wrong"]) * (SECONDS + 0.5) / SECONDS
        r["cpu_ms"], r["own_mb"] = round(cpu / max(done, 1), 3), self.memory()["own_mb"]
        if r["wrong"] or r["broken"]:
            r["sample"] = self.sh("cat load.err")[:300]
        return r

    def lines(self):
        """One job writes many lines: how long until all of them are found, and what it costs."""
        t, before = time.time(), self.ticks()
        sid = self.call("jobs", "job_create", {"req": {"spec": {"name": "test_lines", "script": f"seq {LINES}", "interpreter": "sh"}}})
        self.call("jobs", "job_wait", {"req": {"sid": sid, "timeout_ms": 60000}})
        # Two lines in one answer: the last one has to be there, and be the last.
        while (last := [x["line"] for x in self.call("jobs", "job_logs", {"req": {"sid": sid, "lines": 2}})][-1:]) != [str(LINES)] and time.time() - t < 30:
            time.sleep(0.05)
        return {"seconds": round(time.time() - t, 2), "cpu_ms": self.ticks() - before, "complete": last == [str(LINES)]}

    def rest(self, seconds=8):
        a = self.ticks()
        time.sleep(seconds)
        return round((self.ticks() - a) / seconds / 10, 2)


def main():
    (REPO / "target/performance").mkdir(parents=True, exist_ok=True)
    subprocess.run(["cc", "-O2", "-pthread", str(HERE / "load.c"), "-o", str(REPO / "target/performance/load")], check=True)
    began = os.getloadavg()[0]
    boxes = {"rust": Box("rust", RUST), "blood": Box("blood", REPO / "target/hproc")}
    out = {"start": {}, "cases": {}, "lines": {}, "idle": {}, "after": {}}
    try:
        for b in boxes.values():
            b.fill()
            time.sleep(2)
            out["idle"][b.who] = b.rest()
            b.start["filled"] = b.memory()
            print(b.who, "is filled", b.start, "idle", out["idle"][b.who], flush=True)
        for who in ("rust", "blood", "blood", "rust"):
            for c in CASES:
                r = boxes[who].measure(c)
                out["cases"].setdefault(f"{c[0]} ×{c[1]}", {}).setdefault(who, []).append(r)
            out["lines"].setdefault(who, []).append(boxes[who].lines())
            print(who, "measured", flush=True)
        for b in boxes.values():
            out["start"][b.who], out["after"][b.who] = b.start, b.memory()
    finally:
        for b in boxes.values():
            subprocess.run(["podman", "rm", "-f", "-t", "0", b.name], capture_output=True)
    out["load_of_the_machine"] = [round(began, 1), round(os.getloadavg()[0], 1)]
    (REPO / "target/performance.json").write_text(json.dumps(out, indent=1))
    middle = lambda rows, k: statistics.median(r[k] for r in rows)
    print("| Case | a second: Rust | Blood | CPU ms: Rust | Blood | p50 ms: Rust | Blood | p99 ms: Rust | Blood | wrong: Rust | Blood |\n|---|---|---|---|---|---|---|---|---|---|---|")
    for name, by in out["cases"].items():
        cells = [f"{middle(by[w], 'per_second'):,.0f}" for w in boxes] + [f"{middle(by[w], 'cpu_ms'):.2f}" for w in boxes]
        cells += [f"{middle(by[w], k) / 1000:.1f}" for k in ("p50_us", "p99_us") for w in boxes] + [str(sum(r["wrong"] + r["broken"] for r in by[w])) for w in boxes]
        print(f"| {name} | " + " | ".join(cells) + " |")
        for w in boxes:
            for r in by[w]:
                if "sample" in r:
                    print("   ", w, r["sample"])
    for k in ("lines", "idle", "start", "after", "load_of_the_machine"):
        print(k, json.dumps(out[k]))


if __name__ == "__main__":
    main()
