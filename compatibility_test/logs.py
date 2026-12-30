"""The domains logs and system: the same calls to both. All jobs and sources are named `test_l_...` and are deleted at the end."""
import sys, time
from service import BLOOD, RUST, bad, both, call, plain, same
import service

SRC = "test_l_src"


def work(s):
    side = "r" if s == RUST else "b"
    job = f"test_l_{side}_job"
    out, sids = {}, []
    ask = lambda m, p: call(s, "logs", m, p)
    call(s, "logs", "log_delete", {"filter": {"src": SRC}})
    t = 1767000000
    for i, (lvl, err, text) in enumerate([("info", False, "Hello one"), ("warning", False, "two"), ("error", False, "three"), ("info", True, "four é"), ("critical", False, "five\tx\ny")]):
        out[f"insert {i}"] = ask("log_insert", {"entry": {"src": f"{SRC}.web", "tags": ["a", f"n:{i}"], "epoch": t + i, "level": lvl, "error": err, "content": text}})
    out["batch"] = ask("log_insert_batch", {"entries": [{"src": f"{SRC}.db", "epoch": t, "level": "debug", "content": "b1"}, {"src": "", "epoch": t, "level": "info", "content": "no"}, {"src": f"{SRC}.a.b.c", "epoch": t, "level": "notice", "content": "deep"}]})
    out["no src"] = ask("log_insert", {"entry": {"epoch": t, "level": "info", "content": "x"}})
    time.sleep(1.2)
    f = {"src": SRC}
    for name, more in {"all": {}, "star": {"src": SRC + ".*"}, "web": {"src": SRC + ".web"}, "limit": {"limit": 2}, "offset": {"offset": 2, "limit": 2}, "tags": {"tags": ["n:1"]}, "from": {"epoch_from": t + 2}, "to": {"epoch_to": t + 1},
                       "min": {"level_min": "warning"}, "max": {"level_max": "info"}, "loglevel": {"loglevel_min": 3, "loglevel_max": 4}, "errors": {"error_only": True}, "contains": {"contains": " hELLo "}, "none": {"src": "test_l_nothing"}}.items():
        out["find " + name] = sorted(ask("log_find", {"filter": {**f, **more}}), key=lambda e: (-e["epoch"], e["src"], e["content"]))
        out["count " + name] = ask("log_count", {"filter": {**f, **more}})
    web = {"src": SRC + ".web"}
    out["content"] = ask("log_find_content", {"filter": web})
    out["tail"] = ask("log_tail", {"filter": web})
    out["children"] = ask("log_sources_children", {"prefix": SRC})
    out["sources"] = [x for x in ask("log_sources", {"force_refresh": True}) if x.startswith(SRC)]
    for name, flt in {"nothing": {}, "level": {"src": SRC, "level_min": "info"}, "two": {"src": SRC, "tags": ["a"], "offset": 3}}.items():
        out["delete " + name] = ask("log_delete", {"filter": flt})
    out["delete"] = ask("log_delete", {"filter": f})
    out["after"] = ask("log_count", {"filter": f})
    # The lines of a job.
    sid = call(s, "jobs", "job_create", {"req": {"spec": {"name": job, "script": "echo out; echo 'ERROR bad' >&2; echo last", "interpreter": "bash"}}})
    sid = sid["sid"] if isinstance(sid, dict) and "sid" in sid else sid
    out["job made"] = isinstance(sid, str)
    call(s, "jobs", "job_wait", {"req": {"sid": sid, "timeout_ms": 5000}})
    time.sleep(1.2)
    sids.append(sid)
    out["job"] = sorted(ask("log_find", {"filter": {"job_sids": [sid]}}), key=lambda e: e["content"]) if out["job made"] else sid
    out["bad sid"] = ask("log_find", {"filter": {"job_sids": ["!!"]}})
    out["no service"] = ask("log_find", {"filter": {"service": "test_l_none"}})
    out["job deleted"] = ask("log_delete", {"filter": {"job_sids": [sid]}})
    call(s, "jobs", "job_delete", {"sid": sid})
    sysc = lambda m, p={}: call(s, "system", m, p)
    out["ping"] = sysc("ping")
    out["tree none"] = sysc("process_tree", {"name": "test_l_none"})
    out["info"] = sorted(sysc("info"))
    st = sysc("stats")
    out["stats"] = sorted(st)
    out["counts"] = sorted(sysc("job_counts")), sorted(sysc("system_job_stats"))
    pf = sysc("performance")
    out["performance"] = sorted(pf)
    raw[s] = st, pf, sysc("info"), sysc("state")
    for e in out["job"]:
        e["epoch"] = "<now>"
    text = plain(out, sids)
    import json
    return json.loads(json.dumps(text).replace(f"_{side}_", "_x_"))


raw = {}
rust, blood = both(work)
for k in rust:
    same(k, [rust[k], blood.get(k)])
a, b = raw[RUST], raw[BLOOD]
print("machine, rust then blood:")
for k in ("memory_total_bytes", "memory_used_bytes", "cpu_percent", "process_count", "network_rx_bytes", "server_memory_bytes", "load_avg_1", "host_uptime_s", "disks"):
    print("   ", k, str(a[0].get(k))[:260], "|", str(b[0].get(k))[:260])
print(b[2], "\n" + str(b[3])[:300])
print(f"{service.bad} differ")
sys.exit(service.bad > 0)
