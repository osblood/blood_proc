"""The socket with HTTP and JSON (`rpc.sock`), as older programs use it: the same requests at both. Only things
named `test_http` are made, and taken away."""
import json, os, pathlib, re, subprocess, sys
from service import BLOOD, RUST, both, same
import service

# HERO_BOX: a container where both run, for a Hero whose hero_proc is Blood already.
BOX = os.environ.get("HERO_BOX")
IN_BOX = ["podman", "exec", BOX] if BOX else []
ROOT = pathlib.Path("/home/hero" if BOX else pathlib.Path.home()) / "hero/var/sockets/local"
JSON = ["-H", "content-type: application/json"]


def ask(s, path, *more):
    r = subprocess.run([*IN_BOX, "curl", "-s", "-m", "15", "-w", "\n%{http_code}", "--unix-socket", ROOT / s / "rpc.sock", "http://x" + path, *more], capture_output=True, text=True)
    text, code = r.stdout.rsplit("\n", 1)
    try:
        return code, json.loads(text)
    except ValueError:
        return code, text


def rpc(s, domain, body, *more):
    return ask(s, f"/api/{domain}/rpc", *JSON, *more, "-d", body if isinstance(body, str) else json.dumps(body))


def q(method, params=None, id=1):
    return {"jsonrpc": "2.0", "id": id, "method": method, **({} if params is None else {"params": params})}


def old_forms(s):
    """What programs with an older contract send (hlab, an old lab), and the answer in the form that they read."""
    side, out = "r" if s == RUST else "b", {}
    name = f"test_http_{side}"
    spec = {"name": name, "script": "echo hi", "interpreter": "agent", "ai_config": None, "sid": "x"}
    sid = rpc(s, "jobs", q("job_create", {"req": {"spec": spec}}))[1].get("result")
    rpc(s, "jobs", q("job_wait", {"req": {"sid": sid, "timeout_ms": 8000}}))
    j = lambda method, params: rpc(s, "jobs", q(method, params))
    f = {"name": name, "limit": 1}
    old = j("job_query", {"filter": {**f, "created_after_ms": 1000}})[1]["result"]
    out["an old job"] = [{k: v if k in ("action_sid", "service_sid", "run_sid", "exit_code") else type(v).__name__ for k, v in x.items() if k not in ("run_count", "pid")} for x in old]
    out["old times are in ms"] = [x["finished_at"] > 10**12 for x in old]
    out["an old name"] = [sorted(x) for x in j("jobs_find", {"filter": f})[1]["result"]]
    out["fields without their parameter"] = [sorted(x) for x in j("job_query", {**f, "strange": 1})[1]["result"]]
    out["unknown fields"] = [sorted(x) for x in j("job_query", {"filter": {**f, "strange": {"a": 1}}, "more": 2})[1]["result"]]
    svc = f"{name}_svc"
    made = j("service_quick_submit", {"service": {"name": svc, "status": "start", "restart": "never", "class": "user", "action_names": [svc], "actions": [{"sid": svc, "name": svc, "script": "exec sleep 60", "interpreter": "agent", "input_schema": "", "is_process": True}]}})[1]
    out["an old service"] = made.get("error", "made")
    j("service_start", {"name": svc})
    out["by name"] = j("service_status", {"name": svc}), j("service_status", [svc]), j("service_is_running", {"name": svc, "x": 1})
    full = j("service_status_full", {"name": svc})[1].get("result", {"jobs": []})
    out["jobs of an old service"] = [sorted(k for k in x["job"] if k not in ("pid", "exit_code", "run_count")) for x in full["jobs"]]
    j("service_stop", {"name": svc})
    j("service_delete", {"sid": svc})
    j("job_delete_matching", {"filter": {"name": svc}})
    j("job_delete", {"sid": sid})
    entry = {"src": name, "loglevel": 3, "content": "old", "epoch": 1798600000, "tags": []}
    rpc(s, "logs", q("log_insert", {"entry": entry}))
    rpc(s, "logs", q("log_insert_batch", {"entries": [entry]}))
    out["an old log line"] = sorted((x.get("level"), x.get("line", x.get("content"))) for x in rpc(s, "logs", q("log_find", {"filter": {"src": name}}))[1]["result"])
    rpc(s, "logs", q("log_delete", {"filter": {"src": name}}))
    return json.loads(json.dumps(out).replace(name, "<test>"))


def work(s):
    out = {
        "no page": ask(s, "/nothing"), "no page health": ask(s, "/health"), "not a post": ask(s, "/api/system/rpc"),
        "no domain": rpc(s, "nodomain", q("ping")), "domains": ask(s, "/api/domains.json"),
        "ping": rpc(s, "system", q("ping")), "id is a text": rpc(s, "system", q("ping", {}, "a")), "empty list": rpc(s, "system", q("ping", [])),
        "no method": rpc(s, "system", q("nix", {})), "no id": rpc(s, "system", {"jsonrpc": "2.0", "method": "ping"}),
        "many": rpc(s, "system", [q("ping"), q("nix", {}, 2)]), "not found": rpc(s, "jobs", q("service_status", {"sid": "test_nobody"})),
        "for another": rpc(s, "system", q("info", {}), "-H", "X-Hero-Person;"), "for another, ping": rpc(s, "system", q("ping", {}), "-H", "X-Hero-Peer: aa"),
        "a flow of ours": rpc(s, "system", q("ping", {}), "-H", "X-Hero-Flow: test_http"),
        "a long text": len(rpc(s, "logs", q("log_find", {"filter": {"src": "x" * 100000}}))[1].get("result", "?")),
    }
    for name, r in {"not json": rpc(s, "system", "{bad"), "wrong params": rpc(s, "jobs", q("service_status", {"nome": 1}))}.items():
        out[name] = r[0], r[1]["error"]["code"]
    out.update(old_forms(s))
    code, health = ask(s, "/health.json")
    out["health"] = code, sorted(health), health["status"], health["service"] == s
    code, doc = ask(s, "/api/jobs/openrpc.json")
    out["document"] = code, sorted(m["name"] for m in doc["methods"])
    out["info"] = sorted(rpc(s, "system", q("info", {}))[1]["result"])
    return json.loads(re.sub(rf"\b({s}|{RUST})\b", "<name>", json.dumps(out)))


if __name__ == "__main__":
    rust, blood = both(work)
    for k in rust:
        same(k, [rust[k], blood[k]])
    print(f"{service.bad} differ")
    sys.exit(service.bad > 0)
