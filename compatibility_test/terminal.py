"""Sessions of the domain `terminal`: make, type, look, wait, split, move, end. All are in the branch `test_term` and are ended there."""
import json, re, sys, time
from service import BLOOD, RUST, both, call, plain, same
from streams_of import Stream
import service

ROOT = "test_term"
UNSURE = ("job_sid", "pid", "ppid", "created_at", "last_output_at", "last_input_at", "cpu_percent", "memory_bytes", "uptime_secs", "elapsed_ms", "total_bytes")


def bare(x):
    if isinstance(x, dict):
        return {k: "?" if k in UNSURE else bare(v) for k, v in x.items()}
    return [bare(v) for v in x] if isinstance(x, list) else x


def work(s):
    try:
        return checks(s)
    finally:
        call(s, "terminal", "terminal_kill", {"req": {"name": ROOT, "recursive": True}})


def checks(s):
    out = {}
    t = lambda m, **req: call(s, "terminal", "terminal_" + m, {"req": req})
    n = lambda m, **params: call(s, "terminal", "terminal_" + m, params)
    r = lambda x: f"{ROOT}/{x}"
    sees = lambda name, text, **more: t("wait", name=r(name), pattern=text, timeout_ms=6000, **more).get("matched")
    # What is refused
    for what, req in {"no name": dict(name=""), "slash at the end": dict(name="a/"), "deep": dict(name="1/2/3/4/5/6/7/8/9"), "strange": dict(name="a b"), "reserved": dict(name="jobs/x"), "no shell": dict(name=r("x"), shell="/no/sh"), "shell with a space": dict(name=r("x"), shell="/a b"), "no folder": dict(name=r("x"), cwd="/no/dir"), "no run": dict(name=r("x"), run="test_no_run")}.items():
        out["create: " + what] = t("create", **req)
    out["get nobody"] = n("get", name=r("no"))
    # A plain shell: its prompt is the same everywhere
    env = dict(shell="/bin/sh", cwd="/tmp")
    a = t("create", name=r("dev/a"), command="PS1='% '; echo begun", cols=90, rows=20, **env)
    out["created"] = bare({**a, "foreground": "?", "process_count": "?", "title": "?", "cwd_now": "?"})
    out["begun"] = sees("dev/a", "begun")
    out["name taken"] = t("create", name=r("dev/a"), **env)
    t("write", name=r("dev/a"), text="PS1='% '; stty -echo; clear", enter=True)
    time.sleep(0.5)
    out["write"] = t("write", name=r("dev/a"), text="printf '\\033[1;31mred\\033[0m plain \\033]0;my title\\007\\n'; cd /usr; echo $HERO_TERM_SESSION $TERM", enter=True)
    out["seen"] = sees("dev/a", "xterm-256color")
    time.sleep(0.2)
    out["screen"] = t("screen", name=r("dev/a"))
    c = t("screen", name=r("dev/a"), ansi=True)["text"]
    out["screen with colors"] = [re.sub(r"\x1b\[[0-9;]*m", "", c), bool(re.search(r"\x1b\[[0-9;]*31[0-9;]*mred", c))]
    out["last lines"] = {k: v for k, v in t("scrollback", name=r("dev/a"), lines=2).items() if k != "total_bytes"}
    b = t("scrollback", name=r("dev/a"), ansi=True, max_bytes=30)
    out["last bytes"] = [len(b["text"]), b["truncated"], b["ansi"]]
    out["base64"] = t("write", name=r("dev/a"), data_b64="ZWNobyBiNjQK")
    out["seen base64"] = sees("dev/a", "b64")
    out["wrong base64"] = "data_b64" in t("write", name=r("dev/a"), data_b64="!!").get("error", "")
    out["no pattern"] = t("wait", name=r("dev/a"), pattern="")
    w = t("wait", name=r("dev/a"), pattern="never there", timeout_ms=300)
    out["wait in vain"] = [w["matched"], 290 < w["elapsed_ms"] < 900]
    out["resize"] = t("resize", name=r("dev/a"), cols=70, rows=10)
    out["resize to 0"] = t("resize", name=r("dev/a"), cols=0, rows=10)
    t("write", name=r("dev/a"), text="stty size", enter=True)
    out["seen size"] = sees("dev/a", "10 70")
    t("write", name=r("dev/a"), text="sleep 77", enter=True)
    time.sleep(0.5)
    st = n("stats", name=r("dev/a"))
    out["stats"] = bare({**st, "processes": [{**p, "foreground": p["foreground"]} for p in st["processes"]]})
    out["get"] = bare(n("get", name=r("dev/a")))
    out["ctrl-c"] = t("send_keys", name=r("dev/a"), keys=["C-c"])
    time.sleep(0.4)
    out["after ctrl-c"] = n("stats", name=r("dev/a")).get("foreground")
    t("write", name=r("dev/a"), text="sleep 78", enter=True)
    time.sleep(0.4)
    out["signal"] = t("signal", name=r("dev/a"), signal="int")
    time.sleep(0.4)
    out["after the signal"] = n("stats", name=r("dev/a")).get("foreground")
    out["wrong signal"] = t("signal", name=r("dev/a"), signal="FOO")
    out["keys"] = t("send_keys", name=r("dev/a"), keys=["echo", "Space", "kéy", "Enter"])
    out["seen keys"] = sees("dev/a", "kéy", scrollback=True)
    # Beside it, copied and moved
    out["split"] = bare({**t("split", name=r("dev/a"), dir="v"), "foreground": "?", "cwd_now": "?", "process_count": "?", "title": "?"})
    out["wrong split"] = t("split", name=r("dev/a"), dir="up")
    out["duplicate"] = [t("duplicate", name=r("dev/a")).get("name"), t("duplicate", name=r("dev/a")).get("name")]
    out["list"] = [x["name"] for x in n("list", prefix=ROOT)]
    out["tree"] = [(x["path"], x["leaf"], x["parent"], x["depth"], x["is_session"], x["sessions"]) for x in n("tree", prefix=ROOT)]
    out["rename a branch"] = t("rename", **{"from": r("dev"), "to": r("ops/x")})
    out["rename nobody"] = t("rename", **{"from": r("dev"), "to": r("y")})
    out["rename inside itself"] = t("rename", **{"from": r("ops"), "to": r("ops/z")})
    out["rename to a name that is taken"] = t("rename", **{"from": r("ops/x/a-2"), "to": r("ops/x/a")})
    out["split of the moved one"] = n("get", name=r("ops/x/a-2")).get("split_of")
    # Bash with our own prompt, and a stream of it
    b = t("create", name=r("bash"), command="echo hello $((40+2))")
    out["bash"] = [b["shell"], b["cols"], b["rows"], sees("bash", "hello 42", scrollback=True)]
    follow = Stream(s, f"api/terminal/events?name={r('bash')}", 10)
    time.sleep(0.9)
    t("write", name=r("bash"), text="echo streamed-$((1+1)); exit 3", enter=True)
    follow.join(5)
    text = "".join(d["text"] for e, d in follow.events if e == "term.output")
    out["stream"] = ["streamed-2" in text, [(e, d["name"]) for e, d in follow.events if e != "term.output"]]
    time.sleep(0.5)
    out["gone after exit"] = n("get", name=r("bash"))
    # The end
    out["kill a group"] = t("kill", name=r("ops"))
    out["kill nobody"] = t("kill", name=r("no"))
    out["kill one"] = t("kill", name=r("ops/x/a-2"))
    out["kill all"] = t("kill", name=ROOT, recursive=True)
    out["nobody left"] = n("list", prefix=ROOT)
    out["no jobs left"] = [x["name"] for x in call(s, "jobs", "job_query", {"filter": {"name_contains": "term_test_term", "limit": 50}}) if x["name"] != "term_test_term_bash"]
    for x in call(s, "jobs", "job_query", {"filter": {"name_contains": "term_test_term", "limit": 50}}):
        call(s, "jobs", "job_delete", {"sid": x["sid"]})
    c = n("dev_catalog")
    # Each shows the services that it keeps itself, and only deployments with one of these: so not the same lists.
    out["catalog"] = {"itself": s == RUST or "hero_proc" in [x["name"] for x in c["services"]], "warning": c["warning"], "of what is here": all(set(d["services"]) <= {x["name"] for x in c["services"]} for d in c["deployments"])}
    return plain(json.loads(json.dumps(out)))


rust, blood = both(work)
for k in rust:
    same(k, [rust[k], blood[k]])
print(f"{service.bad} differ")
sys.exit(service.bad > 0)
