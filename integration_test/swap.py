#!/usr/bin/env python3
"""The program is changed while its services run: hero_proc in Rust becomes ours, ours gets its name hproc, ours becomes ours again, and back to Rust.
Every process must keep its pid and be heard on both sides. All in a container without a network: no real Hero is touched."""
import json, os, pathlib, subprocess, sys, time

HERE = pathlib.Path(__file__).resolve().parent.parent
BIN = pathlib.Path(os.environ.get("PATH_BIN", pathlib.Path.home() / "hero/bin"))
RUST = pathlib.Path(os.environ.get("RUST_HERO_PROC", pathlib.Path.home() / "hero/var/hero_proc_rust/hero_proc"))
# What ours is before it gets the name hproc: OLD_HPROC=~/hero/bin/hero_proc tries the change of a Hero that still has that name.
OLD = pathlib.Path(os.environ.get("OLD_HPROC", HERE / "target/hproc"))
ROUTER = pathlib.Path(os.environ.get("ROUTER", BIN / "hrouter"))
LAB = pathlib.Path.home() / ".local/bin/lab"
BOX, IMAGE = "test_blood_proc_swap", "localhost/test_communicator_box:1"
wrong = 0


def sh(script, ok=True):
    r = subprocess.run(["podman", "exec", BOX, "bash", "-c", "export PATH=~/hero/bin:$PATH; hero_proc() { if [ -x ~/hero/bin/hproc ]; then hproc \"$@\"; else command hero_proc \"$@\"; fi; }; cd; " + script], capture_output=True, text=True, timeout=60)
    if ok and r.returncode:
        raise SystemExit(f"{script}\n{r.stdout}{r.stderr}")
    return (r.stdout + r.stderr).strip()


def good(what, is_so, more=""):
    global wrong
    wrong += not is_so
    print(("ok      " if is_so else "WRONG   ") + what + ("" if is_so else f"\n        {more}"), flush=True)


def until(script, want, secs=20):
    end = time.time() + secs
    while True:
        out = sh(script, ok=False)
        if want(out) or time.time() > end:
            return out
        time.sleep(0.2)


def pids():
    """What the supervisor keeps: its children that live."""
    return sh("ps -o pid=,stat= --ppid $(cat ~/daemon) | grep -v Z | awk '{print $1}'", ok=False)


def heard(name):
    """The newest number that the log of the service has."""
    out = sh(f"hero_proc service logs {name} -n 5", ok=False).split()
    n = [int(w) for w in out if w.isdigit()]
    return max(n) if n else -1


def put(program, name="hproc"):
    sh(f"cp /opt/box/{program} ~/hero/bin/new && mv -f ~/hero/bin/new ~/hero/bin/{name}")


def look(who, before):
    now = pids()
    good(f"{who}: every process kept its pid", now == before, f"{before!r} -> {now!r}")
    states = [sh(f"hero_proc service status {n}", ok=False) for n in ("test_one", "test_two", "hero_router")]
    good(f"{who}: the services run", all("running" in s for s in states), states)
    n = heard("test_one")
    later = until("hero_proc service logs test_one -n 1", lambda o: any(w.isdigit() and int(w) > n for w in o.split()))
    good(f"{who}: their output is heard", n > 0 and any(w.isdigit() and int(w) > n for w in later.split()), f"{n} {later}")
    job = sh("hero_proc job list", ok=False)
    good(f"{who}: the job runs on", "test_nap" in job and "running" in job, job)
    # Older programs ask here, and not over hero_router.
    web = sh("curl -s -m 10 --unix-socket ~/hero/var/sockets/local/hero_proc/rpc.sock http://x/api/jobs/rpc -H 'content-type: application/json' -d '" + json.dumps({"jsonrpc": "2.0", "id": 1, "method": "service_status_all", "params": {}}) + "'", ok=False)
    good(f"{who}: HTTP on its own socket", '"test_one"' in web and '"running"' in web, web)


def main():
    subprocess.run(["podman", "rm", "-f", "-t", "0", BOX], capture_output=True)
    folder = HERE / "target/swap"
    folder.mkdir(parents=True, exist_ok=True)
    for name, file in (("ours", HERE / "target/hproc"), ("old", OLD), ("rust", RUST), ("router", ROUTER), ("reflex", BIN / "hero_reflex")):
        subprocess.run(["cp", str(file), str(folder / name)], check=True)
    if LAB.exists() and not (folder / "lab").exists():
        subprocess.run(["cp", str(LAB), str(folder / "lab")], check=True)
    if "written in Blood" in subprocess.run([str(folder / "rust"), "--help"], capture_output=True, text=True).stdout:
        raise SystemExit("hero_proc here is ours: name the Rust one in RUST_HERO_PROC")
    subprocess.run(["podman", "run", "-d", "--rm", "--name", BOX, "--network", "none", "--cpus", "4", "--memory", "2g", "-v", f"{folder}:/opt/box:ro", "--user", "hero", IMAGE, "sleep", "600"], check=True, capture_output=True)
    try:
        sh("mkdir -p ~/hero/bin; cp /opt/box/router ~/hero/bin/hero_router")
        put("rust", "hero_proc")
        sh("setsid ~/hero/bin/hero_proc --server > ~/proc.log 2>&1 < /dev/null &")
        until("hero_proc system ping", lambda o: "running" in o)
        sh("hero_proc -q service add hero_router && hero_proc -q service add-job hero_router hero_router --exec 'exec ~/hero/bin/hero_router --server' --restart always && hero_proc -q service start hero_router")
        for n in ("one", "two"):
            sh(f"hero_proc -q service add test_{n} && hero_proc -q service add-job test_{n} test_{n} --exec 'i=0; while :; do : tick_{n}; i=$((i+1)); echo $i; sleep 0.2; done' && hero_proc -q service start test_{n}")
        sh("hero_proc -q job submit test_nap --exec 'sleep 777; echo woke'")
        until("test -S ~/hero/var/sockets/local/hero_router/rpc_bin.sock && echo yes", lambda o: "yes" in o)
        daemon = sh("pgrep -f 'hero_proc --server' | head -1 | tee ~/daemon")
        time.sleep(1)
        before = pids()
        good("four processes run under Rust", len(before.split()) == 4, before)
        put("old", "hero_proc")
        said = sh("hero_proc --upgrade=hero_proc", ok=False)
        good("Rust -> ours", "now" in said, said + "\n" + sh("tail -20 ~/proc.log"))
        good("it is ours, under the same pid", "written in Blood" in sh("$(readlink /proc/" + daemon + "/exe) --help"), daemon)
        look("ours", before)
        # As `make take-over` does it: the server that runs follows its file.
        sh("mv ~/hero/bin/hero_proc ~/hero/bin/hproc")
        put("ours")
        said = sh("hproc --upgrade=hero_proc", ok=False)
        good("ours gets the name hproc", "now" in said and sh("readlink /proc/" + daemon + "/exe").endswith("/hero/bin/hproc") and "no" in sh("test -e ~/hero/bin/hero_proc || echo no", ok=False), said + "\n" + sh("tail -20 ~/proc.log"))
        look("ours as hproc", before)
        said = sh("hproc --upgrade=hero_proc", ok=False)
        good("ours -> ours", "now" in said, said)
        look("ours again", before)
        # A supervisor starts the router, so it must do without one. The command line of ours then has to work too.
        sh("hero_proc service stop hero_router")
        until("pgrep -x hero_router || echo gone", lambda o: "gone" in o)
        good("without a router: our command line works", "test_one" in sh("hero_proc service list", ok=False))
        sh("hero_proc service start hero_router", ok=False)
        good("without a router: ours starts it", until("curl -s --unix-socket ~/hero/var/sockets/local/hero_router/rpc.sock -X POST http://l/local/hero_proc/api/system/rpc -H 'content-type: application/json' -d '{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"ping\",\"params\":{}}'", lambda o: "true" in o).endswith("true}"))
        # The lines of a job also go to hero_logger, which is a part of hero_reflex.
        sh("cp /opt/box/reflex ~/hero/bin/hero_reflex; hero_proc -q service add hero_reflex && hero_proc -q service add-job hero_reflex hero_reflex --exec 'exec ~/hero/bin/hero_reflex --server' --restart always && hero_proc -q service start hero_reflex")
        until("test -S ~/hero/var/sockets/local/hero_logger/ingest.sock && echo yes", lambda o: "yes" in o)
        time.sleep(1.5)
        sh("hero_proc -q job submit test_copied --exec 'echo to the logger; echo a bad one >&2'")
        ask = "curl -s --unix-socket ~/hero/var/sockets/local/hero_router/rpc.sock -X POST http://l/local/hero_reflex/api/logging/rpc -H 'content-type: application/json' -d '" + json.dumps({"jsonrpc": "2.0", "id": 1, "method": "log_find", "params": {"query": {"src": "proc.job.test_copied", "limit": 10}}}) + "'"
        said = until(ask, lambda o: "to the logger" in o and "a bad one" in o)
        good("hero_logger has a copy of the lines of a job", "to the logger" in said and "action:test_copied" in said, said + sh("tail -5 ~/proc.log"))
        sh("hero_proc service stop hero_reflex && hero_proc service remove hero_reflex", ok=False)
        before = pids()
        if LAB.exists():
            sh("mkdir -p ~/.local/bin; cp /opt/box/lab ~/.local/bin/lab")
            out = sh("timeout 30 ~/.local/bin/lab service list 2>&1", ok=False)
            good("lab can ask ours", "cannot query" not in out, out)
        sh("mv ~/hero/bin/hproc ~/hero/bin/hero_proc")
        put("rust", "hero_proc")
        said = sh("/opt/box/ours --upgrade=hero_proc", ok=False)
        good("ours -> Rust", "now" in said, said + "\n" + sh("tail -20 ~/proc.log"))
        look("Rust again", before)
    finally:
        if "--keep" not in sys.argv:
            subprocess.run(["podman", "rm", "-f", "-t", "0", BOX], capture_output=True)
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
