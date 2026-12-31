#!/usr/bin/env python3
"""Who asked, when the call came through hero_router: a program at its socket or its port, a tool of an agent, a person, and the service
directory, which does the work later. Our supervisor and the router (ROUTER=...) in a container without a network: no real Hero is touched."""
import json, os, pathlib, subprocess, sys, time

HERE = pathlib.Path(__file__).resolve().parent.parent
ROUTER = pathlib.Path(os.environ.get("ROUTER", HERE.parent / "blood_router/target/hrouter"))
BOX, IMAGE = "test_blood_proc_asked", "localhost/test_communicator_box:1"
SOCKET = "--unix-socket ~/hero/var/sockets/local/hero_router/rpc.sock http://l"
PORT = "http://127.0.0.1:9988"
PERSON = "ab" * 20
wrong = 0


def sh(script):
    r = subprocess.run(["podman", "exec", BOX, "bash", "-c", "export PATH=~/hero/bin:$PATH; cd; " + script], capture_output=True, text=True, timeout=60)
    return (r.stdout + r.stderr).strip()


def good(what, is_so, more=""):
    global wrong
    wrong += not is_so
    print(("ok      " if is_so else "WRONG   ") + what + ("" if is_so else f"\n        {more}"), flush=True)


def asked():
    """The oldest first."""
    return [l for l in sh("hproc log query proc.asked -n 1000").splitlines() if "asked by" in l][::-1]


def lines_of(do, want=1):
    before = len(asked())
    said = do()
    for _ in range(50):
        now = asked()
        if len(now) >= before + want:
            break
        time.sleep(0.1)
    return said, now[before:] if len(now) > before else []


def post(to, method, params, more=""):
    """With the pid of the curl that asks."""
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    return sh(f"curl -s -m 20 {to} -H 'content-type: application/json' {more} -d '{body}' & echo PID $!; wait")


def pid(said):
    return next(l.split()[1] for l in said.splitlines() if l.startswith("PID"))


def main():
    folder = HERE / "target/asked"
    folder.mkdir(parents=True, exist_ok=True)
    for name, file in (("hproc", HERE / "target/hproc"), ("hrouter", ROUTER)):
        subprocess.run(["cp", str(file), str(folder / name)], check=True)
    subprocess.run(["podman", "rm", "-f", "-t", "0", BOX], capture_output=True)
    subprocess.run(["podman", "run", "-d", "--rm", "--name", BOX, "--network", "none", "--cpus", "4", "--memory", "2g", "-v", f"{folder}:/opt/box:ro", "--user", "hero", IMAGE, "sleep", "600"], check=True, capture_output=True)
    try:
        sh("mkdir -p ~/hero/bin; cp /opt/box/* ~/hero/bin/; setsid ~/hero/bin/hproc --server > ~/proc.log 2>&1 < /dev/null &")
        for _ in range(100):
            if "running" in sh("hproc system ping"):
                break
            time.sleep(0.1)
        sh("hproc -q service add hrouter && hproc -q service add-job hrouter hrouter --exec 'exec ~/hero/bin/hrouter --server' --restart always && hproc -q service start hrouter")
        sh("hproc -q service add test_one && hproc -q service add-job test_one test_one --exec 'exec sleep 777' && hproc -q service start test_one")
        for _ in range(100):
            if "ok" in sh(f"curl -s -m 2 {PORT}/health"):
                break
            time.sleep(0.1)

        for where, to in (("socket", SOCKET), ("port", PORT)):
            said, got = lines_of(lambda: post(f"{to}/local/hero_proc/api/jobs/rpc", "service_restart", {"sid": "test_one"}))
            good(f"a program at the {where} of the router", '"result":true' in said and len(got) == 1 and "asked by `curl " in got[0] and f"(pid {pid(said)}, in " in got[0] and "through hero_router, user " in got[0], (said, got))

        two = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "service_restart", "params": {"sid": "test_one"}})
        said, got = lines_of(lambda: sh(f"U={PORT}/local/hero_proc/api/jobs/rpc; curl -s -m 20 $U $U -H 'content-type: application/json' -d '{two}' & echo PID $!; wait"), 2)
        good("two calls on one connection", len(got) == 2 and all(f"(pid {pid(said)}," in l for l in got), (said, got))

        said, got = lines_of(lambda: sh("""for i in $(seq 8); do curl -s -m 20 """ + f"{SOCKET}/local/hero_proc/api/jobs/rpc -H 'content-type: application/json' -d '{two}'" + """ > /dev/null & echo PID $!; done; wait"""), 8)
        pids = {l.split()[1] for l in said.splitlines() if l.startswith("PID")}
        named = {l.split("(pid ")[1].split(",")[0] for l in got if "(pid " in l}
        good("eight at the same moment, each by its own name", len(got) == 8 and named == pids, (pids, got))

        said, got = lines_of(lambda: post(f"{SOCKET}/local/hero_proc/api/jobs/rpc", "service_restart", {"sid": "test_one"}, f"-H 'x-hero-person: {PERSON}'"))
        good("a person without rights is refused, and not noted", '"error"' in said and got == [], (said, got))

        hello = sh(f"curl -s -D - -m 20 {SOCKET}/local/mcp/hero_proc -H 'content-type: application/json' -d '" + '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' + "'")
        token = next((l.split(":")[1].strip() for l in hello.splitlines() if l.lower().startswith("mcp-session-id")), "")
        said, got = lines_of(lambda: post(f"{SOCKET}/local/mcp/hero_proc/jobs", "tools/call", {"name": "service_restart", "arguments": {"sid": "test_one"}}, f"-H 'mcp-session-id: {token}'"))
        good("a tool of an agent", len(got) == 1 and f"(pid {pid(said)}, " in got[0] and "through hero_router" in got[0], (hello, said, got))

        # The router stops it later in its own name; the one that asked waits for that, as lab and the screens do.
        ask = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "action_run", "params": {"request": {"action": "restart", "names": ["test_one"]}}})
        said, got = lines_of(lambda: sh(f"bash -c 'curl -s {SOCKET}/local/hero_router/api/servicedir/rpc -H \"content-type: application/json\" -K -; true' <<< 'data = {json.dumps(ask)}'"))
        good("the service directory names who asked it", len(got) == 1 and "through hero_router" in got[0] and "hrouter --server" not in got[0], (said, got))

        sh("hproc -q service stop test_one")
        good("the command line is not said to come through the router", "through" not in asked()[-1] and "asked by `hproc" in asked()[-1], asked()[-1])

        # A command goes straight to the supervisor: it must not need the router, also not to be noted.
        said = sh(f"R=$(pgrep -f '[h]router --server' | head -1); (sleep 0.3; kill -STOP $R; sleep 4; kill -CONT $R) & sleep 1; time hproc service start test_one")
        good("a command does not wait for a router that hangs", "real\t0m0" in said or "real\t0m1" in said, said)
    finally:
        if wrong:
            print(sh("tail -n 20 ~/proc.log; hproc service logs hrouter -n 20"))
        subprocess.run(["podman", "rm", "-f", "-t", "0", BOX], capture_output=True)
    print("all good" if not wrong else f"{wrong} WRONG")
    return wrong > 0


if __name__ == "__main__":
    sys.exit(main())
