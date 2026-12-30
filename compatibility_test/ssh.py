"""The domain `ssh` against a container with an SSH server: keys, first contact, commands, copies, tunnels, and what goes wrong.
The container, the keys, the known host and the files are of this test, and are gone after it. Needs podman and `ssh`."""
import http.client, json, os, re, shutil, socket, subprocess, sys, time
from service import BLOOD, RUST, both, call, plain, same
import service

HERE = os.path.dirname(os.path.abspath(__file__))
BOX, IMAGE, PORT = "test_blood_proc_ssh", "localhost/test_blood_proc_ssh:1", 22022
WORD = "test_word 1"
FILES = os.path.expanduser("~/hero/var/blood_proc/test_ssh")
UNSURE = ("sid", "job_sid", "elapsed_ms", "duration_ms", "created_at", "first_seen", "started_at", "connected_at", "public_key", "fingerprint")


def box(*a, **k):
    return subprocess.run(["podman", *a], capture_output=True, text=True, **k)


def start_box():
    if box("image", "exists", IMAGE).returncode:
        box("build", "-q", "-t", IMAGE, os.path.join(HERE, "../integration_test/ssh_box"))
    box("rm", "-f", BOX)
    r = box("run", "-d", "--rm", "--name", BOX, "-p", f"127.0.0.1:{PORT}:22", IMAGE)
    if r.returncode:
        sys.exit(r.stderr)
    for _ in range(100):
        if "listening" in box("logs", BOX).stderr + box("logs", BOX).stdout:
            return
        time.sleep(0.1)


def bare(x):
    if isinstance(x, dict):
        return {k: "?" if k in UNSURE and v else bare(v) for k, v in x.items()}
    return [bare(v) for v in x] if isinstance(x, list) else x


def work(s):
    try:
        return checks(s)
    finally:
        for t in call(s, "ssh", "ssh_tunnel_list", {}):
            if t["name"].startswith("test_ssh"):
                call(s, "ssh", "ssh_tunnel_close", {"sid": t["job_sid"]})
        for x in call(s, "jobs", "job_query", {"filter": {"name_contains": "test_ssh", "limit": 200}}):
            call(s, "jobs", "job_delete", {"sid": x["sid"]})
        for k in call(s, "ssh", "ssh_key_list", {}):
            if k["name"].startswith("test_ssh"):
                call(s, "ssh", "ssh_key_delete", {"name": k["name"]})
        call(s, "ssh", "ssh_known_host_delete", {"host": f"127.0.0.1:{PORT}"})


def checks(s):
    out, mine = {}, f"{FILES}/{s}"
    os.makedirs(f"{mine}/tree/deep", exist_ok=True)
    for name, text in {"one.txt": "first\n", "a b's.txt": "space\n", "tree/x": "xx", "tree/deep/é": "é"}.items():
        open(f"{mine}/{name}", "w").write(text)
    c = lambda m, **req: call(s, "ssh", "ssh_" + m, {"req": req})
    n = lambda m, **params: call(s, "ssh", "ssh_" + m, params)
    at = dict(host="127.0.0.1", port=PORT, user="tester", ssh_key="test_ssh_a")

    def ended(sid):
        """How a job went: its state, exit code and error, and its lines."""
        if isinstance(sid, dict):
            if "sid" not in sid:
                return ["refused", None, sid.get("error"), []]
            sid = sid["sid"]
        j = call(s, "jobs", "job_wait", {"req": {"sid": sid, "timeout_ms": 20000}})
        if "status" not in j:
            return ["no answer", None, j.get("error"), []]
        return [j["status"], j.get("exit_code"), j.get("error"), sorted((l["stream"], l["line"]) for l in call(s, "jobs", "job_logs", {"req": {"sid": sid, "lines": 100}}))]

    # Keys
    k = c("key_generate", name="test_ssh_a", comment="who made it")
    out["generate"] = [k["name"], k["key_type"], k["comment"], bool(re.fullmatch(r"ssh-ed25519 \S+ who made it", k["public_key"])), k["fingerprint"].startswith("SHA256:")]
    out["generate again"] = c("key_generate", name="test_ssh_a")
    out["wrong name"] = c("key_generate", name="a/b")
    out["usual comment"] = c("key_generate", name="test_ssh_b")["comment"].split("@")[0]
    out["get nobody"] = n("key_get", name="test_ssh_no")
    out["delete nobody"] = n("key_delete", name="test_ssh_no")
    out["default nobody"] = n("key_set_default", name="test_ssh_no")
    for what, words in {"plain": ["-N", ""], "locked": ["-N", "se cret"]}.items():
        path = f"{mine}/key_{what}"
        if not os.path.exists(path):
            subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-C", "from a file", "-f", path, *words], check=True)
        key = open(path).read()
        print_of = subprocess.run(["ssh-keygen", "-lf", path + ".pub"], capture_output=True, text=True).stdout.split()[1]
        if what == "locked":
            out["import without its passphrase"] = c("key_import", name="test_ssh_locked", private_key=key)
            out["import with a wrong one"] = c("key_import", name="test_ssh_locked", private_key=key, passphrase="no")
        k = c("key_import", name="test_ssh_" + what, private_key=key, passphrase="se cret" if what == "locked" else None)
        out["import " + what] = [k["comment"], k["key_type"], k["fingerprint"] == print_of, k["public_key"] == open(path + ".pub").read().strip()]
    out["import of no key"] = c("key_import", name="test_ssh_c", private_key="hello").get("error", "").split(":")[1:2]
    out["ensure one that is there"] = c("key_ensure", name="test_ssh_a")["comment"]
    # First contact, and the way in
    out["no host"] = c("exec", host=" ", script="true")
    out["host with a port"] = c("test", host="box:22")["error"]
    out["nobody listens"] = c("test", **{**at, "port": 1})["error"].replace(" (os error 111)", "")
    out["no such key"] = c("test", **{**at, "ssh_key": "test_ssh_no"})["error"]
    out["not let in"] = bare(c("test", **at))
    out["host is known now"] = [h["key_type"] for h in n("known_host_list") if h["host"] == f"127.0.0.1:{PORT}"]
    out["wrong password"] = c("key_authorize", **at, password="no")
    out["no password"] = c("key_authorize", **at, password="")
    a = c("key_authorize", **at, password=WORD)
    out["authorize"] = {**a, "host_fingerprint": a["host_fingerprint"][:7]}
    a = c("key_authorize", **at, password=WORD)
    out["authorize again"] = [a["added"], a["key_login_ok"]]
    t = c("test", **at)
    out["test"] = {**bare(t), "host_fingerprint": t["host_fingerprint"] == a["host_fingerprint"]}
    # Commands
    out["run"] = bare(c("run", **at, cmd=["printf", "%s|", "a b", "it's", "$HOME", "é"], name="test_ssh_run"))
    out["run in a folder"] = c("run", **at, cmd=["sh", "-c", "pwd; echo $A; echo bad >&2; exit 3"], dir="/usr", env={"A": "x 'y'"}, name="test_ssh_run")
    out["run in a folder"] = bare(out["run in a folder"])
    out["run nothing"] = c("run", **at, cmd=[])
    out["run no program"] = [c("run", **at, cmd=["/no/program"], name="test_ssh_run")["exit_code"]]
    r = c("run", **at, cmd=["sleep", "2"], wait_ms=200, name="test_ssh_run")
    out["run is not done"] = [r["done"], r["status"], r.get("exit_code")]
    r = c("run_result", sid=r["sid"])
    out["run is done"] = [r["done"], r["status"], r["exit_code"]]
    out["wrong interpreter"] = c("exec", **at, script="x", interpreter="perl")
    out["exec bash"] = ended(c("exec", **at, script="for i in 1 2; do echo $i; done\necho \"$BASH_VERSION\" | cut -c1", name="test_ssh_exec"))
    out["exec python"] = ended(c("exec", **at, script="#!/usr/bin/env python3\nprint('é'.upper())", name="test_ssh_exec"))
    out["exec killed"] = ended(c("exec", **at, script="kill -9 $$", name="test_ssh_exec"))[:2]
    out["exec reads nothing"] = ended(c("exec", **at, script="cat; echo end", name="test_ssh_exec"))
    out["exec with 300 KB"] = ended(c("exec", **at, script="head -c 300000 /dev/zero | tr '\\0' 'x' | fold -w 1000 | tail -1 | wc -c", name="test_ssh_exec"))
    out["exec on a terminal"] = [x if i < 3 else [l[1] for l in x] for i, x in enumerate(ended(c("exec", **at, script="test -t 0 && test -t 1 && echo both", tty=True, name="test_ssh_exec")))]
    r = ended(c("exec", **{**at, "port": 1}, script="true", name="test_ssh_exec"))
    out["exec with nobody there"] = [r[0], r[1], r[2].replace(" (os error 111)", "")]
    job = c("exec", **at, script="trap 'echo stopping; exit 0' TERM; echo begun; sleep 1000 & wait", name="test_ssh_exec")
    time.sleep(1.5)
    out["stop"] = [call(s, "jobs", "job_stop", {"sid": job}), call(s, "jobs", "job_get", {"sid": job})["status"]]
    time.sleep(1)
    out["nothing left of it"] = box("exec", BOX, "sh", "-c", "for p in /proc/[0-9]*; do tr '\\0' ' ' <$p/cmdline 2>/dev/null; echo; done").stdout.count("sleep 1000")
    slow = {"req": {"spec": {"name": "test_ssh_slow", "script": "sleep 900", "timeout_ms": 1500, "target": {"kind": "ssh", **at}}}}
    out["too slow"] = ended(call(s, "jobs", "job_create", slow))[0]
    # Copies. The two services have a folder each, there too.
    there = f"/home/tester/{s}"
    box("exec", BOX, "su", "tester", "-c", f"mkdir -p {there}/in")
    place = lambda text: re.sub(r":22[12]0(\d)\b", r":WEB+\1", text.replace(mine, "HERE").replace(there, "THERE")) if isinstance(text, str) else [place(x) for x in text] if isinstance(text, (list, tuple)) else text
    copy = lambda mode, l, r, **more: place(ended(c("copy", **at, mode=mode, local_path=l, remote_path=r, name="test_ssh_copy", **more)))
    out["upload"] = copy("upload", f"{mine}/one.txt", f"{there}/two.txt")
    out["upload in a folder"] = copy("upload", f"{mine}/a b's.txt", f"{there}/in")
    out["upload a tree"] = copy("upload", f"{mine}/tree", f"{there}/in", recursive=True)[:3]
    out["upload a folder as a file"] = copy("upload", f"{mine}/tree", f"{there}/in")
    out["upload nothing"] = copy("upload", f"{mine}/no", f"{there}/in")
    out["files there"] = place(sorted(box("exec", BOX, "find", there, "-type", "f").stdout.split("\n")))
    out["download"] = copy("download", f"{mine}/new/back.txt", f"{there}/two.txt")
    out["download a tree"] = copy("download", f"{mine}/new", f"{there}/in", recursive=True)[:3]
    out["download nothing"] = copy("download", f"{mine}/new", f"{there}/no")[:2]
    out["download a folder as a file"] = copy("download", f"{mine}/new/z", f"{there}/in")
    out["files here"] = place(sorted(os.path.join(d, f) for d, _, fs in os.walk(f"{mine}/new") for f in fs))
    # Tunnels, to a web server in the box
    web = 22100 if s == RUST else 22200
    box("exec", "-d", BOX, "python3", "-m", "http.server", "-b", "127.0.0.1", "-d", there, str(web))

    def link(name, want, secs=8):
        for _ in range(secs * 5):
            mine = [t for t in n("tunnel_list") if t["name"] == name]
            if mine and mine[0].get("link") == want:
                break
            time.sleep(0.2)
        return {k: place(v) for k, v in bare(mine[0]).items()} if mine else None

    def get(port=None, path=None):
        """What comes through, or how it fails: the last of a few tries."""
        for _ in range(10):
            try:
                return fetch(port, path)
            except (OSError, http.client.HTTPException) as e:
                last = type(e).__name__
                time.sleep(0.3)
        return last

    def fetch(port, path):
        x = http.client.HTTPConnection("127.0.0.1", port or 80, timeout=5)
        if path:
            x.sock = socket.socket(socket.AF_UNIX)
            x.sock.connect(path)
        x.request("GET", "/two.txt")
        return x.getresponse().read().decode()

    t = dict(name="test_ssh_tunnel", mode="local", bind_port=web + 1, dest_port=web, **at)
    out["tunnel without a name"] = c("tunnel_open", **{**t, "name": " "})
    out["tunnel without a port"] = c("tunnel_open", **{**t, "dest_port": 0})
    sid = c("tunnel_open", **t)
    out["tunnel"] = link("test_ssh_tunnel", "up")
    out["tunnel of that name"] = c("tunnel_open", **t)
    # The web server in the box may need a moment too.
    end = time.time() + 5
    while "Error" in (got := get(web + 1)) + "Error" * ("Disconnected" in got) and time.time() < end:
        time.sleep(0.2)
    out["through the tunnel"] = got
    out["close"] = n("tunnel_close", sid="test_ssh_tunnel")
    out["close again"] = n("tunnel_close", sid="test_ssh_tunnel")
    out["closed"] = [call(s, "jobs", "job_get", {"sid": sid})["status"], [x for x in n("tunnel_list") if x["name"] == "test_ssh_tunnel"]]
    sock = f"{mine}/t.sock"
    c("tunnel_open", **{**t, "name": "test_ssh_sock", "bind_port": 0, "bind_socket": sock, "health_path": "/two.txt"})
    out["tunnel with a socket"] = place(json.dumps(link("test_ssh_sock", "up"), sort_keys=True))
    out["through the socket"] = [get(path=sock), oct(os.stat(sock).st_mode & 0o777)]
    n("tunnel_close", sid="test_ssh_sock")
    end = time.time() + 5
    while os.path.exists(sock) and time.time() < end:
        time.sleep(0.05)
    out["the socket is gone"] = not os.path.exists(sock)
    c("tunnel_open", **{**t, "name": "test_ssh_remote", "mode": "remote", "bind_port": web + 2, "dest_port": PORT})
    out["remote tunnel"] = link("test_ssh_remote", "up")
    out["through the remote tunnel"] = box("exec", BOX, "python3", "-c", f"import socket; print(socket.create_connection(('127.0.0.1',{web + 2}),5).recv(4))").stdout.strip()
    n("tunnel_close", sid="test_ssh_remote")
    c("tunnel_open", **{**t, "name": "test_ssh_bad", "port": 1})
    x = link("test_ssh_bad", "retrying")
    out["tunnel to nobody"] = [x["status"], x["link"], x["last_error"].replace(" (os error 111)", "")]
    n("tunnel_close", sid="test_ssh_bad")
    # Known hosts
    out["forget nobody"] = n("known_host_delete", host="test_no_host")
    out["forget no host"] = n("known_host_delete", host="[::1")
    out["forget"] = n("known_host_delete", host=f"127.0.0.1:{PORT}")
    out["new again"] = c("test", **at)["new_host"]
    return plain(json.loads(json.dumps(out)))


def other_key(s):
    """The box comes back with another key: nobody goes in then."""
    call(s, "ssh", "ssh_key_generate", {"req": {"name": "test_ssh_a"}})
    at = dict(host="127.0.0.1", port=PORT, user="tester", ssh_key="test_ssh_a")
    call(s, "ssh", "ssh_test", {"req": at})
    return at


if __name__ == "__main__":
    start_box()
    try:
        rust, blood = both(work)
        for k in rust:
            same(k, [rust[k], blood[k]])
        both(other_key)
        start_box()
        r, b = [re.sub(r"SHA256:[^ ,]+", "SHA256:x", call(s, "ssh", "ssh_test", {"req": dict(host="127.0.0.1", port=PORT, user="tester", ssh_key="test_ssh_a")})["error"]) for s in (RUST, BLOOD)]
        same("another key", [r, b])
        for s in (RUST, BLOOD):
            call(s, "ssh", "ssh_key_delete", {"name": "test_ssh_a"})
            call(s, "ssh", "ssh_known_host_delete", {"host": f"127.0.0.1:{PORT}"})
    finally:
        box("rm", "-f", BOX)
        shutil.rmtree(FILES, ignore_errors=True)
    print(f"{service.bad} differ")
    sys.exit(service.bad > 0)
