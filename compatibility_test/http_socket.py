"""The socket with HTTP and JSON (`rpc.sock`), as older programs use it: the same requests at both. In the Rust one it only reads."""
import json, pathlib, re, subprocess, sys
from service import BLOOD, RUST, both, same
import service

ROOT = pathlib.Path.home() / "hero/var/sockets/local"
JSON = ["-H", "content-type: application/json"]


def ask(s, path, *more):
    r = subprocess.run(["curl", "-s", "-m", "15", "-w", "\n%{http_code}", "--unix-socket", ROOT / s / "rpc.sock", "http://x" + path, *more], capture_output=True, text=True)
    text, code = r.stdout.rsplit("\n", 1)
    try:
        return code, json.loads(text)
    except ValueError:
        return code, text


def rpc(s, domain, body, *more):
    return ask(s, f"/api/{domain}/rpc", *JSON, *more, "-d", body if isinstance(body, str) else json.dumps(body))


def q(method, params=None, id=1):
    return {"jsonrpc": "2.0", "id": id, "method": method, **({} if params is None else {"params": params})}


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
