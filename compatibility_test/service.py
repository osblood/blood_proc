"""The two services of a comparison, and calls to them through hero_router. RUST is the hero_proc of this Hero: only jobs, runs,
schedules and services that a test made itself, all named `test_...`, are changed there, and they are deleted at the end."""
import json, pathlib, re, subprocess, time
from concurrent.futures import ThreadPoolExecutor

repo = pathlib.Path(__file__).resolve().parent.parent
caller = repo.parent / "blood_router/target/hrouter"
RUST, BLOOD = "hero_proc", "blood_proc"
bad = 0

# What we do in another way on purpose, or because of where the test stands. More of each is in the manual, "Blood and Rust".
KNOWN = {
    "not there": "a sid that nobody can have is `not found` in ours, and an internal error in Rust",
    "no program": "ours says why without the name of the library of Rust",
    "exec reads nothing": "a script that reads its input ends in ours, and hangs for ever in Rust",
}


def call(service, domain, method, params, timeout=90):
    """The answer, or {"error": ...}."""
    r = subprocess.run([caller, "call", service, domain, method, json.dumps(params)], capture_output=True, text=True, timeout=timeout)
    return {"error": r.stderr.strip()} if r.returncode else json.loads(r.stdout or "null")


def both(work):
    """The same work at both, at the same time."""
    with ThreadPoolExecutor(2) as pool:
        return list(pool.map(work, [RUST, BLOOD]))


def plain(x, sids=()):
    """Without what differs by nature: numbers of rows, times, flows, pids, what was used and the name of the program."""
    text = json.dumps(x, sort_keys=True, ensure_ascii=False)
    for s in sids:
        text = text.replace(s, "<sid>")
    text = re.sub(r'"(created_at|started_at|finished_at|updated_at|run_at|timestamp_ms|pid|run_count|cpu_time_ms|max_rss_kb|cpu_percent|memory_bytes|uptime_secs|stats_samples)": ("[^"]*"|[\d.]+)', r'"\1": "<n>"', text)
    text = re.sub(r"flow:[0-9a-z]{4,6}", "flow:<f>", text)
    return json.loads(text.replace("blood_proc", "hero_proc").replace("hproc service", "hero_proc service"))


def same(what, answers):
    global bad
    rust, blood = answers
    ok = rust == blood
    if not ok and what in KNOWN:
        return print("known  ", f"{what}: {KNOWN[what]}")
    bad += not ok
    print("same   " if ok else "DIFFERS", what)
    if not ok:
        for line in list(differences(rust, blood))[:12]:
            print("    " + line)


def differences(a, b, at=""):
    """Each place where two answers differ."""
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted({*a, *b}):
            yield from differences(a.get(k, "(none)"), b.get(k, "(none)"), f"{at}.{k}")
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            yield from differences(x, y, f"{at}[{i}]")
    elif a != b:
        yield f"{at}\n        rust  {json.dumps(a, ensure_ascii=False)[:400]}\n        blood {json.dumps(b, ensure_ascii=False)[:400]}"


def cases(all_of_them, picked, at_once=6):
    """Runs the cases side by side. A difference counts when it is there three times: on a busy machine one of the two is late now and then."""
    began = time.time()
    names = [c for c in all_of_them if not picked or any(p in c for p in picked)]

    def answers(name):
        for _ in range(3):
            a = all_of_them[name]()
            if a[0] == a[1] or name in KNOWN:
                break
        return a

    with ThreadPoolExecutor(at_once) as pool:
        for name, a in zip(names, pool.map(answers, names)):
            same(name, a)
    print(f"{len(names)} cases, {bad} differ, {time.time() - began:.0f} s")
    return int(bad > 0)
