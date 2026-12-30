"""The live lines of a job, of a service and of all, over HTTP through hero_router as a screen has them. The same at both.
With a job and a service together Rust's web path takes the job; ours refuses, as the method of the contract does."""
import json, sys, time
from service import BLOOD, RUST, both, call, same
from streams_of import Stream
import service

SCRIPT = "sleep 1.5; for i in 1 2 3; do echo line $i; sleep 0.2; done; echo 'WARN oops' >&2; sleep 0.3"


def work(s):
    side = "r" if s == RUST else "b"
    job = f"test_s_{side}_job"
    sid = call(s, "jobs", "job_create", {"req": {"spec": {"name": job, "script": SCRIPT, "interpreter": "bash"}}})
    time.sleep(0.5)
    ways = {"job lines": f"api/logs/events?job_sid={sid}", "job": f"api/logs/events?job={sid}", "all": "api/logs/events"}
    all_ = {n: Stream(s, p) for n, p in ways.items()}
    all_["job"].join(12)
    all_["job lines"].join(2)
    for x in all_.values():
        x.curl.kill()
    out = {}
    for n, x in all_.items():
        ev = [e for e in x.events if job in json.dumps(e) or n != "all"]
        out[n] = json.loads(json.dumps(ev).replace(sid, "<sid>").replace(f"_{side}_", "_x_"))
        for e in out[n]:
            if isinstance(e[1], dict):
                for k in ("epoch", "job_id"):
                    e[1].pop(k, None)
                e[1]["tags"] = sorted(t for t in e[1].get("tags", []) if not t.startswith("flow:"))
    call(s, "jobs", "job_delete", {"sid": sid})
    return out


rust, blood = both(work)
for k in rust:
    same(k, [rust[k], blood[k]])
print(f"{service.bad} differ")
sys.exit(service.bad > 0)
