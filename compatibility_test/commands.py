#!/usr/bin/env python3
"""The same commands to the command line of hero_proc and to ours, both at the service blood_proc.

Each has its own services and jobs: test_cli_a (Rust) and test_cli_b (ours), taken away at the end.
Compared: what is written, and the exit code. Numbers that differ by nature (sids, pids, times, memory) are not."""
import os, re, subprocess, sys, concurrent.futures

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.expanduser("~")
RUST = [f"{HOME}/hero/var/hero_proc_rust/hero_proc", "--socket", f"{HOME}/hero/var/sockets/local/blood_proc/rpc_bin.sock"]
OURS = [f"{HERE}/target/hproc"]
WHO = {"a": RUST, "b": OURS}

def run(who, args, typed="", secs=40):
    try:
        p = subprocess.run(WHO[who] + args, input=typed, capture_output=True, text=True, timeout=secs)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        text = lambda b: (b or b"").decode() if isinstance(b, (bytes, type(None))) else b
        return "still busy", text(e.stdout), text(e.stderr)

# How it is told to use a command is worded otherwise; which jobs were still running when it looked is chance.
HELP = re.compile(r"^\s*tip: |^Usage: |^\[following job ")

def plain(text, who):
    other = "b" if who == "a" else "a"
    text = text.replace(f"test_cli_{who}", "test_cli_X").replace("hproc", "hero_proc").replace("blood_proc", "hero_proc")
    text = "\n".join(l for l in text.split("\n") if not HELP.search(l) and (who == "_" or f"test_cli_{other}" not in l))
    # Whether a follower comes before or after the job begins is a matter of milliseconds.
    text = re.sub(r"\[no live job; waiting for one to start[^\n]*\n?", "", text)
    text = re.sub(r"SHA256:\S+|AAAA\S+", "KEY", text)
    text = re.sub(r"\b0[0-9a-z]{3}\b", "SID", text)
    text = re.sub(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(\.\d+)?(Z|\+00:00)?", "TIME", text)
    text = re.sub(r"\b\d+(\.\d+)? ?(ms|MB|KB|GB|B|%|s)\b|\d+\.\d+%", "N", text)
    text = re.sub(r"(?<![\w.-])\d{2,}(?![\w-])", "N", text)
    # The variables of a job come in any order in Rust.
    text = re.sub(r'"env": \{\n(.*?)\n *\}', lambda m: "ENV " + " ".join(sorted(x.strip(" ,") for x in m[1].split("\n"))), text, flags=re.S)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return re.sub(r"[ \t]+", " ", re.sub(r"[ \t]+$", "", text, flags=re.M)).strip()

def story(who):
    """All steps for one of the two. Gives (what was asked, exit code, out, err) of each."""
    s, out, sids = f"test_cli_{who}", [], {}
    def do(*args, typed="", keep=None, secs=40):
        args = [a.replace("$S", s) for a in args]
        for k, v in sids.items(): args = [a.replace(f"${k}", v) for a in args]
        code, o, e = run(who, args, typed, secs)
        if keep:
            m = re.search(r"\b(0[0-9a-z]{3})\b", o.replace(s, ""))
            sids[keep] = m.group(1) if m else "0"
        shown = " ".join(a.replace(s, "$S") for a in args)
        out.append((re.sub(r"\b0[0-9a-z]{3}\b", "SID", shown), code, plain(o, who), plain(e, who)))
    # services
    do("service", "add", "$S")
    do("service", "add", "$S_dep", "--description", "what the other needs", "--class", "system")
    do("service", "add", "$S", "--requires", "$S_dep", "--description", "a service")
    do("service", "add-job", "$S_dep", "main", "--exec", "echo dep; sleep 600")
    do("service", "add-job", "$S", "main", "--exec", "echo hello $NAME; echo bad >&2; sleep 600", "--env", "NAME=you")
    do("service", "add-job", "$S", "first", "--exec", "echo ready", "--restart", "never")
    do("service", "add-job", "$S", "two", "--exec", "echo two; sleep 600", "--depends-on", "first")
    do("service", "add-job", "$S", "three", "--exec", "true", "--depends-on", "nobody")
    do("service", "add-job", "$S_nope", "x", "--exec", "true")
    do("service", "why", "$S")
    do("service", "status", "$S")
    do("service", "start", "$S")
    do("service", "start", "$S", "--tree")
    do("service", "status", "$S")
    do("--format", "json", "service", "status", "$S")
    do("status", "$S")
    do("service", "ps", "$S")
    do("service", "why", "$S")
    do("service", "tree")
    do("service", "logs", "$S")
    do("logs", "$S")
    do("system", "stats", "$S")
    do("service", "restart", "$S")
    do("service", "stop", "$S")
    do("service", "status", "$S")
    do("service", "start", "$S")
    do("service", "kill", "$S")
    do("service", "remove", "$S_nope")
    # jobs of one time
    do("job", "submit", "$S_job", "--exec", "echo one; echo two >&2; exit 0", keep="RUN")
    do("run", "get", "$RUN")
    do("--format", "json", "run", "get", "$RUN")
    do("--format", "json", "service", "ps", "$S")
    do("run", "logs", "$RUN", "-f", secs=6)
    do("run", "logs", "$RUN")
    do("run", "stats", "$S_job")
    do("job", "logs", "--name", "$S_job")
    do("job", "submit", "$S_at", "--exec", "echo later", "--at", "+1h", keep="JOB")
    do("job", "status", "$JOB")
    do("--format", "json", "job", "status", "999999999")
    do("job", "logs", "$JOB")
    do("job", "cancel", "$JOB")
    do("job", "status", "$JOB")
    do("job", "retry", "$JOB")
    do("job", "logs", "$JOB", "-f", secs=6)
    do("--format", "json", "job", "get", "$S", "$JOB")
    do("job", "get", "$S", "$JOB")
    do("job", "delete", "$S", "$JOB")
    do("job", "submit", "$S_no", "--exec", "true", "--at", "yesterday")
    do("job", "submit", "$S_no", "--exec", "true", "--yolo")
    do("job", "submit", "$S_no", "--exec", "true", "--env", "NOVALUE")
    do("job", "submit", "$S_bad", "--exec", "echo it breaks; exit 3", "-f", secs=6)
    do("job", "submit", "$S_far", "--exec", "true", "--ssh", "a@h1", "--node", "n1")
    do("run", "delete", "$RUN", typed="n\n")
    do("run", "delete", "$RUN", "--yes")
    do("run", "get", "$RUN")
    # ssh, without a machine
    do("ssh", "key", "generate", "$S_key", "--comment", "a test")
    do("ssh", "key", "get", "$S_key")
    do("ssh", "key", "get", "$S_nokey")
    do("ssh", "key", "delete", "$S_key")
    do("ssh", "key", "delete", "$S_key")
    do("ssh", "forget", "root@$S.invalid")
    do("ssh", "test", "nobody@127.0.0.1", "--port", "1")
    do("ssh", "copy", "a", "b")
    do("ssh", "tunnel", "open", "$S_t", "h", "-L", "nonsense")
    do("ssh", "tunnel", "close", "$S_t")
    # logs
    do("log", "query", "$S_none")
    do("log", "find", "--service", "$S", "--since", "nonsense")
    do("log", "prune", "--older-than-days", "9999", "--dry-run")
    do("log", "export", "--service", "$S_none")
    do("debug", "procs", "$S")
    # away
    do("service", "remove", "$S")
    do("service", "status", "$S")
    return out

def clean(who):
    for x in ("", "_dep"): run("b", ["service", "remove", f"test_cli_{who}{x}"])
    code, o, _ = run("b", ["--format", "json", "run", "list"])
    import json
    for r in json.loads(o or "[]"):
        if r["name"].startswith(f"test_cli_{who}"): run("b", ["run", "delete", str(r["sid"]), "--yes"])
    code, o, _ = run("b", ["--format", "json", "job", "list", "--owner", "standalone"])
    for x in json.loads(o or "[]"):
        j = x.get("job", x)
        if j["name"].startswith(f"test_cli_{who}"):
            subprocess.run([f"{HERE}/../blood_router/target/hrouter", "call", "blood_proc", "jobs", "job_delete", json.dumps({"sid": j["sid"]})], capture_output=True)

def main():
    for w in WHO: clean(w)
    with concurrent.futures.ThreadPoolExecutor() as pool:
        rust, ours = pool.map(story, "ab")
    # Lists of all there is: both look at the same moment, before anything is taken away.
    for args in (["service", "list"], ["service", "list", "--sort", "memory"], ["service", "tree"], ["job", "list"], ["job", "list", "--archived"], ["run", "list"], ["ssh", "key", "list"]):
        for form in ([], ["--format", "json"]):
            for story_, who in ((rust, "a"), (ours, "b")):
                code, o, e = run(who, form + args)
                story_.append((" ".join(form + args), code, plain(o, "_"), plain(e, "_")))
    for w in WHO: clean(w)
    same = 0
    for r, b in zip(rust, ours):
        if r == b: same += 1; continue
        print(f"differs: {r[0]}")
        for name, x, y in (("exit code", r[1], b[1]), ("out", r[2], b[2]), ("err", r[3], b[3])):
            if x != y: print(f"  {name}\n    Rust: " + str(x).replace("\n", "\n          ") + "\n    ours: " + str(y).replace("\n", "\n          "))
    print(f"{same} same, {len(rust) - same} differ")
    return 0 if same == len(rust) else 1

if __name__ == "__main__": sys.exit(main())
