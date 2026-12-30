"""Terminals of the domain `pty`: open, attach, type, resize, read, take over, signal and close, with every refusal.
The sessions are named `test_pty_...`. Each is closed at the end, and its job deleted."""
import base64, json, re, sys, time, uuid
from service import BLOOD, RUST, both, call, plain, same
from streams_of import Stream
import service

b64 = lambda s: base64.b64encode(s.encode()).decode()
SHELL = "stty -echo; printf 'ready\\n'; while read x; do echo \"got $x\"; stty size; done"


def pty(s, method, req):
    return call(s, "pty", "pty_" + method, req)


def output(s, sid, start="0", until="", wait=6):
    """All bytes from an offset, until a text is in them."""
    text, end = b"", time.time() + wait
    while time.time() < end:
        c = pty(s, "read", {"req": {"sid": sid, "from": start, "wait_ms": 500}})
        if "error" in c:
            return c
        text += base64.b64decode(c["data_b64"])
        start = c["next"]
        if c["eof"] or (until and until in text.decode(errors="replace")):
            break
    return text.decode(errors="replace")


def work(s):
    sids = []
    try:
        return checks(s, sids)
    finally:
        for x in sids:
            pty(s, "close", {"req": {"sid": x, "op_id": "end", "signal": "KILL"}})
            call(s, "jobs", "job_delete", {"sid": x})


def checks(s, sids):
    out = {}
    tag = "r" if s == RUST else "b"

    def openit(name, **more):
        r = pty(s, "open", {"req": {"op_id": str(uuid.uuid4()), "name": f"test_pty_{name}", **more}})
        if "sid" in r:
            sids.append(r["sid"])
        return r

    out["capabilities"] = pty(s, "capabilities", {})
    # What is refused
    out["no op_id"] = pty(s, "open", {"req": {"op_id": " ", "name": "test_pty_x"}})
    out["no name"] = openit("x" * 130)
    out["bad name"] = openit("a b")
    out["empty program"] = openit("empty", argv=[""])
    out["no folder"] = openit("nodir", argv=["sh"], cwd="/does/not/exist")
    out["no program"] = openit("noprog", argv=["/does/not/exist"])
    out["unknown sid"] = pty(s, "info", {"sid": "zzzz9"})
    # A session
    op = str(uuid.uuid4())
    req = {"op_id": op, "name": "test_pty_main", "argv": ["sh", "-c", SHELL], "cols": 100, "rows": 30, "tags": ["test_tag"], "env": {"HERO_PTY_X": "1", "FOO": "bar"}, "cwd": "/tmp"}
    a = pty(s, "open", {"req": req})
    sid = a["sid"]
    sids.append(sid)
    out["opened"] = {k: v for k, v in a.items() if k not in ("ring_end", "termios")}
    out["opened again"] = pty(s, "open", {"req": req})["sid"] == sid
    out["name taken"] = openit("main", argv=["sh"])
    out["first output"] = output(s, sid, until="ready")
    out["listed"] = [x["name"] for x in pty(s, "list", {"filter": {"tag": "test_tag"}}) if x["state"] != "exited"]
    inc = a["incarnation"]
    w = pty(s, "attach", {"req": {"sid": sid, "role": "writer", "op_id": "x1"}})
    out["writer"] = w
    out["writer again"] = pty(s, "attach", {"req": {"sid": sid, "role": "writer", "op_id": "x1"}})["attachment_id"] == w["attachment_id"]
    v = pty(s, "attach", {"req": {"sid": sid, "role": "writer"}})
    out["second writer"] = v
    put = lambda who, epoch, batches, i=inc: pty(s, "write", {"req": {"sid": sid, "attachment_id": who, "writer_epoch": epoch, "incarnation": i, "batches": [{"seq": n, "data_b64": b64(t)} for n, t in batches]}})
    me, epoch = w["attachment_id"], w["writer_epoch"]
    at = pty(s, "info", {"sid": sid})["ring_end"]
    out["type"] = put(me, epoch, [("1", "one\n")])
    out["the same"] = put(me, epoch, [("1", "one\n")])
    out["other bytes"] = put(me, epoch, [("1", "uno\n")])
    out["too early"] = put(me, epoch, [("3", "three\n")])
    out["the missing one"] = put(me, epoch, [("2", "two\n")])
    out["seq 0"] = put(me, epoch, [("0", "x")])
    out["no number"] = put(me, epoch, [("x", "x")])
    out["wrong start"] = put(me, epoch, [("4", "x")], "12")
    out["a viewer types"] = put(v["attachment_id"], epoch, [("4", "x")])
    out["too much"] = put(me, epoch, [("4", "x" * 20000)])
    out["typed"] = output(s, sid, at, "got three\r\n30 100\r\n")
    size = lambda who, e, c, r, after="0": pty(s, "resize", {"req": {"sid": sid, "attachment_id": who, "writer_epoch": e, "after_seq": after, "cols": c, "rows": r}})
    r = size(me, epoch, 5000, 1, "3")
    out["resize"] = {**r, "at_offset": "?"}
    at = r["at_offset"]
    put(me, epoch, [("4", "four\n")])
    out["after the resize"] = output(s, sid, at, "2 500\r\n")
    c = pty(s, "read", {"req": {"sid": sid, "from": at, "max_bytes": 10}})
    out["a part"] = [base64.b64decode(c["data_b64"]).decode(), len(c["resizes"]), int(c["next"]) - int(c["from"]), c["eof"]]
    out["beyond the end"] = re.sub(r"\(\d+\)", "(n)", json.dumps(pty(s, "read", {"req": {"sid": sid, "from": "99999999"}})))
    out["ack"] = pty(s, "ack", {"req": {"sid": sid, "attachment_id": me, "offset": "3"}})
    out["ack of nobody"] = pty(s, "ack", {"req": {"sid": sid, "attachment_id": "no", "offset": "3"}})
    t = pty(s, "takeover", {"req": {"sid": sid, "attachment_id": v["attachment_id"]}})
    out["taken over"] = [t["role"], t["writer_epoch"], t["applied_seq"], len(t["resizes"])]
    out["the old writer"] = put(me, epoch, [("5", "x")])
    out["take over by nobody"] = pty(s, "takeover", {"req": {"sid": sid, "attachment_id": "no"}})
    out["info"] = {k: v_ for k, v_ in pty(s, "info", {"sid": sid}).items() if k not in ("ring_end",)}
    out["detach"] = pty(s, "detach", {"req": {"sid": sid, "attachment_id": v["attachment_id"]}})
    out["detach nobody"] = pty(s, "detach", {"req": {"sid": sid, "attachment_id": "no"}})
    out["wrong signal"] = pty(s, "signal", {"req": {"sid": sid, "signal": "USR1"}})
    out["stats"] = [{**x, "sid": "?", "bytes_out": 0} for x in pty(s, "stats", {})["sessions"] if x["sid"] == sid]
    # Who follows sees all that comes
    follow = Stream(s, f"api/pty/events?sid={sid}", 12)
    time.sleep(0.8)
    w = pty(s, "attach", {"req": {"sid": sid, "role": "writer"}})
    size(w["attachment_id"], w["writer_epoch"], 90, 20)
    put(w["attachment_id"], w["writer_epoch"], [("1", "live\n")])
    time.sleep(0.6)
    out["closed"] = {k: v_ for k, v_ in pty(s, "close", {"req": {"sid": sid, "op_id": "c1"}}).items() if k in ("state", "exit_code", "pid", "name")}
    out["closed again"] = pty(s, "close", {"req": {"sid": sid, "op_id": "c1"}})["state"]
    follow.join(4)
    ev = follow.events
    out["events"] = [n for n, _ in ev if n != "pty.output" and n != "pty.termios"]
    out["event of the size"] = [{**d, "at_offset": "?"} for n, d in ev if n == "pty.resize"]
    out["event of the end"] = [sorted(d) + [d.get("code")] for n, d in ev if n == "pty.exit"]
    out["output seen"] = "got live" in "".join(base64.b64decode(d["data_b64"]).decode() for n, d in ev if n == "pty.output")
    out["type after the end"] = put(me, epoch, [("6", "x")])
    out["signal after the end"] = pty(s, "signal", {"req": {"sid": sid, "signal": "INT"}})
    out["read after the end"] = pty(s, "read", {"req": {"sid": sid, "from": pty(s, "info", {"sid": sid})["ring_end"]}})["eof"]
    job = call(s, "jobs", "job_get", {"sid": sid})
    out["its job"] = {k: job.get(k) for k in ("name", "phase", "exit_code", "error", "tty", "is_process", "description")}
    # A program that asks the terminal, and one that ends by itself
    q = openit("asks", argv=["sh", "-c", "stty raw -echo; printf '\\033[c'; dd bs=1 count=9 2>/dev/null | od -c | head -1; exit 4"])
    out["asks"] = [output(s, q["sid"]), pty(s, "info", {"sid": q["sid"]})["exit_code"]]
    q = openit("signal", argv=["sh", "-c", "trap 'echo caught; exit 7' INT; echo up; while :; do sleep 0.1; done"])
    output(s, q["sid"], until="up")
    out["signal"] = [pty(s, "signal", {"req": {"sid": q["sid"], "signal": "SIGINT"}}), output(s, q["sid"]), pty(s, "info", {"sid": q["sid"]})["exit_code"]]
    q = openit("ring", argv=["sh", "-c", "yes 0123456789 | head -c 40000; sleep 30"], ring_bytes=4096)
    time.sleep(0.7)
    c = pty(s, "read", {"req": {"sid": q["sid"], "from": "0", "max_bytes": 100}})
    out["a small ring"] = [q["ring_bytes"], c["gap"], c["from"], c["ring_end"], len(base64.b64decode(c["data_b64"]))]
    q = openit("shell")
    out["login shell"] = q.get("argv")
    # An own job with a terminal
    j = call(s, "jobs", "job_create", {"req": {"spec": {"name": "test_pty_job", "script": "tty >/dev/null && echo yes $TERM; printf '\\033[31mred\\033[0m\\n\\n'; exit 2", "interpreter": "bash", "tty": True}}})
    sids.append(j)
    d = call(s, "jobs", "job_wait", {"req": {"sid": j, "timeout_ms": 8000}})
    out["job"] = {k: d.get(k) for k in ("phase", "exit_code", "error", "tty")}
    time.sleep(0.5)
    out["lines of the job"] = [l.get("content", l.get("line")) for l in call(s, "jobs", "job_logs", {"req": {"sid": j}})]
    i = pty(s, "info", {"sid": j})
    out["job as a session"] = {k: i.get(k) for k in ("name", "owner", "argv", "state", "exit_code", "cols", "rows", "tags")}
    for x in call(s, "jobs", "job_query", {"filter": {"name_contains": "test_pty_", "limit": 50}}):
        call(s, "jobs", "job_delete", {"sid": x["sid"]})
    text = json.dumps(out)
    for x in sids:
        text = text.replace(x, "<sid>")
    text = re.sub(r'"(incarnation|attachment_id|created_ms|last_activity_ms|sampled_at_offset|ring_end)": ("[^"]*"|\d+)', r'"\1": "<n>"', text)
    text = re.sub(r"incarnation is now \d+", "incarnation is now <n>", re.sub(r'\\"current\\":\s*\\"\d+', '\\"current\\":\\"<n>', text))
    return plain(json.loads(text))


rust, blood = both(work)
for k in rust:
    same(k, [rust[k], blood[k]])
print(f"{service.bad} differ")
sys.exit(service.bad > 0)
