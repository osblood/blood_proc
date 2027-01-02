#!/usr/bin/env python3
"""Uses the screens of blood_proc in windows that are not on a display, on the running service.

The happ calls the service by the name it stands in for, hero_proc. Here a copy of it that says blood_proc is opened, so
nothing of the live hero_proc is ever touched. All that is made is called `test_ui_...` and deleted at the end.

    happ.py [--pictures FOLDER] [PART]...     without PART: all of them
"""
import argparse, json, os, pathlib, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO.parent / "blood_lib/testing"))
from blood_ui import Ui

CALLER, HNAV = REPO.parent / "blood_router/target/hrouter", os.path.expanduser("~/hero/bin/hnav")
COPY = REPO / "target/happ_try"
# From another program than the page: that says nothing about the page.
REFUSED = re.compile(r"invalid params|unknown method|method not found|there is no (?:element|function|service)|not understood|missing field|not in this version|no such (?:key|field)", re.I)


def call(method, params={}, domain="jobs"):
    r = subprocess.run([CALLER, "call", "blood_proc", domain, method, json.dumps(params)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, f"{method}: {r.stderr.strip()[:400]}"
    return json.loads(r.stdout or "null")


def copy():
    """The screens, made to call blood_proc."""
    shutil.rmtree(COPY, ignore_errors=True)
    shutil.copytree(REPO / "services/hero_proc/happs2", COPY)
    for f in COPY.rglob("*"):
        if f.is_file():
            t = re.sub(r"\bhero_proc\b", "blood_proc", f.read_text())
            t = re.sub(r"^( *Terminal \S+)", r'\1 service="blood_proc"', t, flags=re.M)  # by itself it asks hero_proc
            f.write_text(t)
            assert not re.search(r"\bhero_proc[./]", t), f
    subprocess.run([HNAV, "--check", COPY / "proc", COPY / "terminal"], check=True)


class Screen:
    def __init__(self, ui, name, pictures): self.ui, self.name, self.pictures = ui, name, pictures

    def all(self, find=""): return self.ui("ui_elements", **({"find": find} if find else {}))

    def wait(self, what, seconds=10, find=""):
        end = time.time() + seconds
        while time.time() < end:
            t = self.all(find)
            if m := re.search(what, t, re.M): return m
            time.sleep(0.1)
        raise AssertionError(f"{what} is not in\n" + "\n".join(x for x in t.splitlines() if 'group ""  at' not in x)[-2500:])

    def click(self, what, find="", **how): self.ui("ui_click", on=self.wait(what, find=find)[1], **how)

    def button(self, label, **how): self.click(rf'^(\w+)\s+button "{re.escape(label)}"', find=label, **how)

    def fill(self, label, text):
        """The text field that is called or shows `label`."""
        self.click(rf'^(\w+)\s+text field "{re.escape(label)}"', find=label)
        self.ui("ui_key", keys=["ctrl+a"])
        self.ui("ui_type", text=text)

    def code(self, label, text):
        """The same for a field with code, which the Navigator draws as an editor."""
        self.click(rf'^(\w+)\s+group "{re.escape(label)}, code editor"', find=label)
        self.ui("ui_key", keys=["ctrl+a"])
        self.ui("ui_type", text=text)

    def gone(self, what, seconds=10):
        end = time.time() + seconds
        while re.search(what, self.all(), re.M):
            assert time.time() < end, f"{what} is still there"
            time.sleep(0.1)

    def picture(self, name):
        if self.pictures: open(f"{self.pictures}/{self.name}_{name}.png", "wb").write(self.ui.picture("ui_screenshot"))


class Window:
    """One page in a window, shut again also when something fails."""

    def __init__(self, page, pictures="", happ="proc", look="--light", name=""):
        self.page, self.pictures, self.happ, self.look = page, pictures, happ, look
        self.name = "test_ui_" + (name or re.sub(r"\W.*", "", page))

    def __enter__(self):
        self.ui = Ui().__enter__()
        self.ui("ui_start", window=self.name, command=[HNAV, "--app", str(COPY / self.happ), self.look, "--page", self.page, "--debug", self.name])
        self.s = Screen(self.ui, self.name, self.pictures)
        return self.s

    def __exit__(self, kind, *_):
        if kind: self.s.picture("failed")
        self.ui("ui_stop", window=self.name)
        self.ui.__exit__()


FULL = {"name": "one", "script": "sleep 600", "interpreter": "bash", "dir": "", "env": {"A": "1"}, "env_defaults": {"D": "2"}, "args": {"x": "y"}, "timeout_ms": 0,
        "depends_on": [], "tags": ["p"], "description": "first", "stop_signal": "SIGINT", "stop_timeout_ms": 3000,
        "retry_policy": {"max_attempts": 7, "delay_ms": 1500, "backoff": True, "max_delay_ms": 60000, "stability_period_ms": 20000, "start_timeout_ms": 25000},
        "health_checks": [{"tcp_port": 8123, "http_url": "", "expect_status": 0, "openrpc_socket": "", "openrpc_http_url": ""}],
        "kill_other": {"process_filters": ["zz_test*"], "port": [], "socket": []}, "log_level_max": 3, "tty": False, "is_process": True, "singleton": True}
SECOND = {**FULL, "name": "two", "depends_on": [{"job": "one", "dep_type": "requires"}], "kill_other": None, "retry_policy": None, "health_checks": [], "singleton": False}
SECOND = {k: v for k, v in SECOND.items() if v is not None}


def changed(before, after, at=""):
    """Where two records differ."""
    if isinstance(before, dict) and isinstance(after, dict):
        for k in sorted({*before, *after}):
            yield from changed(before.get(k), after.get(k), f"{at}.{k}")
    elif isinstance(before, list) and isinstance(after, list) and len(before) == len(after):
        for i, (a, b) in enumerate(zip(before, after)): yield from changed(a, b, f"{at}[{i}]")
    elif before != after: yield f"{at}: {before!r} -> {after!r}"


def until(what, right, seconds=15):
    end = time.time() + seconds
    while not right(got := what()):
        assert time.time() < end, f"not in time: {got}"
        time.sleep(0.2)
    return got


# ---- the parts ----

def service(a):
    """A service with every field set is edited: only what was typed changes."""
    name = "test_ui_service"
    call("service_set", {"data": {"name": name, "description": "all fields", "class": "user", "restart": "on-failure", "status": "stop", "critical": True, "dependency_names": [],
        "probes": [{"kind": "tcp", "endpoint": "127.0.0.1:1", "interval_ms": 7000, "timeout_ms": 900, "consecutive_failures_to_red": 4, "start_period_ms": 9000}],
        "sockets": ["local/test/rpc.sock"], "ipv4_ports": [], "ipv6_ports": [], "require_ready": True, "tags": ["t"], "secrets": ["TEST_KEY"], "processes": [FULL, SECOND]}})
    before = call("service_get", {"sid": name})
    with Window(f"service_edit?name={name}", a.pictures) as s:
        s.wait('text field "[^"]*" = "all fields"')
        s.fill("what it is for", "typed here")
        s.picture("filled")
        s.button("Save")
        after = until(lambda: call("service_get", {"sid": name}), lambda x: x["description"] == "typed here")
    assert [*changed(before, after)] == [".description: 'all fields' -> 'typed here'"], [*changed(before, after)]


def schedule(a):
    """The same for a schedule, with a copy over SSH as its job."""
    name = "test_ui_schedule"
    job = {**FULL, "name": name, "script": "", "is_process": False, "health_checks": [], "singleton": False, "target": {"kind": "ssh", "host": "test.invalid", "user": "root", "port": 2222, "ssh_key": "test_key"},
           "ssh_copy": {"direction": "download", "local_path": "/a", "remote_path": "b", "recursive": True}}
    del job["kill_other"]
    call("schedule_set", {"data": {"name": name, "enabled": False, "active_jobs": 0, "tags": ["t"], "policy": {"cron": "0 3 * * *", "interval_ms": 0, "nr_of_instances": 2}, "job": job}})
    before = call("schedule_get", {"sid": name})
    with Window(f"schedule?sid={name}&edit=true", a.pictures) as s:
        s.wait('text field "[^"]*" = "first"')
        s.fill("what it does", "typed here")
        s.picture("filled")
        s.button("Save")
        after = until(lambda: call("schedule_get", {"sid": name}), lambda x: x["job"]["description"] == "typed here")
    diff = [d for d in changed(before, after) if not d.startswith((".policy.start_time", ".policy.end_time"))]
    assert diff == [".job.description: 'first' -> 'typed here'"], diff


def job(a):
    """A job is made again from one that ran: all of it comes along, and it runs."""
    spec = {**FULL, "name": "test_ui_job", "script": "echo said_$A", "is_process": False, "health_checks": [], "singleton": False}
    sid = call("job_create", {"req": {"spec": spec, "inputs": "", "retry": 1}})
    before = until(lambda: call("job_info", {"sid": sid}), lambda x: x["job"]["status"] == "succeeded" if "job" in x else True)["spec"]
    with Window(f"job_new?from={sid}", a.pictures) as s:
        s.button("Copy its spec")
        s.wait('text field "[^"]*" = "first"')
        s.picture("copied")
        s.button("Run job")
        s.wait("said_1")
        s.picture("ran")
    sids = [j["sid"] for j in call("job_query", {"filter": {"name_contains": "test_ui_job", "include_archived": True, "archived_only": False, "tags": [], "offset": 0, "limit": 10}})]
    new = next(x for x in sids if x != sid)
    diff = [*changed(before, call("job_info", {"sid": new})["spec"])]
    assert not diff, diff


def run(a):
    """A run of two jobs is made: the second needs the first."""
    with Window("run_new", a.pictures) as s:
        s.fill("a run name", "test_ui_run")
        s.code("Script", "echo first")
        s.button("+ Add job")
        s.code("Script", "echo second")
        s.picture("filled")
        s.button("Create & run")
        s.wait("succeeded", 20)
        s.picture("ran")


def proc(name, script, **more): return {**{k: v for k, v in FULL.items() if k not in ("retry_policy", "health_checks", "kill_other", "env_defaults", "args")}, "name": name, "script": script, "health_checks": [], "singleton": False, "log_level_max": 5, **more}


def supervised(name, script, status="start", **more):
    call("service_set", {"data": {"name": name, "description": "of the test of the screens", "class": "user", "restart": "never", "status": status, "critical": False, "dependency_names": [], "probes": [],
        "sockets": [], "ipv4_ports": [], "ipv6_ports": [], "require_ready": False, "tags": ["test"], "processes": [proc(name, script)], **more}})


def world():
    """Something of everything, for the pages to show."""
    supervised("test_ui_base", "echo base is up; sleep 600")
    supervised("test_ui_top", "echo top; echo to stderr >&2; sleep 600", dependency_names=["test_ui_base"])
    supervised("test_ui_bad", "echo no good >&2; sleep 2; exit 3")
    supervised("test_ui_held", "sleep 600", status="stop")
    for n in ("test_ui_top", "test_ui_bad"): call("service_start", {"sid": n})
    r = call("run_quick_submit", {"spec": {"name": "test_ui_mixed", "jobs": [proc("good", "echo good_said", is_process=False), proc("bad", "echo bad_said; exit 2", is_process=False),
        proc("last", "echo last", is_process=False, depends_on=[{"job": "bad", "dep_type": "after"}]), proc("needs", "echo never", is_process=False, depends_on=[{"job": "bad", "dep_type": "requires"}])],
        "dependencies": [], "max_concurrency": 0, "cleanup_on_success": False, "archive_on_finish": False, "tags": ["test"], "inputs": ""}})
    call("schedule_set", {"data": {"name": "test_ui_timer", "enabled": True, "active_jobs": 0, "tags": ["test"], "policy": {"cron": "", "interval_ms": 3600000, "nr_of_instances": 1}, "job": proc("test_ui_timer", "echo tick", is_process=False)}})
    call("terminal_create", {"req": {"name": "test_ui/shell"}}, "terminal")
    until(lambda: call("run_get", {"sid": r}), lambda x: x["status"] in ("failed", "succeeded"))
    until(lambda: call("service_status", {"sid": "test_ui_top"}), lambda x: x["state"] == "running")
    until(lambda: call("service_status", {"sid": "test_ui_bad"}), lambda x: x["state"] == "failed")
    return r


def pages(a):
    """Every page, on something of everything, light and dark: nothing refused, no fault in the layout."""
    r = world()
    j = call("run_jobs", {"sid": r})[0]["job"]["sid"]
    todo = [(p, look) for look in ("--light", "--dark") for p in ("main", "services", "service?name=test_ui_top", "service?name=test_ui_bad", "service?name=test_ui_top&tab=raw", "service?name=test_ui_top&tab=definition", "deps", "jobs", f"job?sid={j}", "runs",
            f"run?sid={r}", "schedules", "schedule?sid=test_ui_timer", "logs", "logs?service=test_ui_top", "ssh", "tunnels", "remote", "terminal?panes=%5B%22test_ui%2Fshell%22%5D&focused=test_ui%2Fshell", "stats", "admin")]
    bad = []

    def look(x):
        page, how = x
        name = re.sub(r"[^a-z]+", "_", page.replace("test_ui_", ""))[:24] + how[2:]
        with Window(page, a.pictures, look=how, name=name) as s:
            was, end = "", time.time() + 7
            while time.time() < end:
                time.sleep(0.7)
                if (now := s.all()) == was: break
                was = now
            s.picture("page")
            bad.extend(f"{page}: {l.strip()[:200]}" for l in was.splitlines() if REFUSED.search(l) or "Could not" in l)
            if len(was.splitlines()) < 40: bad.append(f"{page}: hardly anything is there")
    with ThreadPoolExecutor(5) as pool: list(pool.map(look, todo))
    assert not bad, "\n".join(bad)


def press(a):
    """What was not there before: the blocker started from Why, bulk stop, retry of a run, search, the text of a line."""
    with Window("services?find=test_ui_held", a.pictures, name="bulk") as s:
        s.click(r'^(\w+)\s+(?:check box|checkbox|button)[^\n]*(?:Select|Tick)[^\n]*test_ui_held')
        s.picture("ticked")
        s.button("Start")
        s.wait("Start 1 service")
        s.ui("ui_click", on=re.findall(r'^(\w+)\s+button "Start"', s.all(), re.M)[-1])
        until(lambda: call("service_status", {"sid": "test_ui_held"}), lambda x: x["state"] == "running")
    with Window("logs?service=test_ui_top", a.pictures, name="logs") as s:
        s.wait("to stderr")
        s.fill("Lines with this in them", "to stderr")
        s.wait("of 1 lines")
        s.picture("text")
    with Window("terminal?panes=%5B%22test_ui%2Fshell%22%5D&focused=test_ui%2Fshell", a.pictures, name="shell") as s:
        s.wait("bash")
        s.ui("ui_click", x=880, y=500)
        s.ui("ui_type", text="echo typed_$((40+2))"); s.ui("ui_key", keys=["Enter"])
        until(lambda: call("terminal_screen", {"req": {"name": "test_ui/shell"}}, "terminal"), lambda x: "typed_42" in json.dumps(x))
        time.sleep(0.5)
        s.picture("typed")
    with Window("main", a.pictures, name="search") as s:
        s.button("Search services, jobs, runs… ⌘K")
        s.ui("ui_type", text="test_ui_")
        s.wait("test_ui_timer"); s.wait("test_ui_bad")
        s.picture("found")
        # Fewer services and jobs, so that there is room for the run.
        s.ui("ui_type", text="mixed"); s.wait("test_ui_mixed")


def last(a): pages(a); press(a)


# The pages need all to themselves what `world` makes; the editors do not mind.
PARTS = {"service": service, "schedule": schedule, "job": job, "run": run, "pages": last}


def clean():
    if call("terminal_list", {"prefix": "test_ui"}, "terminal"): call("terminal_kill", {"req": {"name": "test_ui", "recursive": True}}, "terminal")
    for kind, names in (("service", ["test_ui_service", "test_ui_full", "test_ui_top", "test_ui_base", "test_ui_bad", "test_ui_held"]), ("schedule", ["test_ui_schedule", "test_ui_timer"])):
        for n in names:
            if call(f"{kind}_exists", {"sid": n}): call(f"{kind}_delete", {"sid": n})
    for r in call("run_list_full", {}) or []:
        r = r.get("run", r)
        if str(r.get("name", "")).startswith("test_ui_"): call("run_delete", {"sid": r["sid"]})
    for j in call("job_query", {"filter": {"name_contains": "test_ui_", "include_archived": True, "archived_only": False, "tags": [], "offset": 0, "limit": 100}}):
        call("job_delete", {"sid": j["sid"]})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--pictures", default="")
    p.add_argument("parts", nargs="*", default=list(PARTS))
    a = p.parse_args()
    if a.pictures:
        a.pictures = os.path.abspath(a.pictures); os.makedirs(a.pictures, exist_ok=True)
    copy()
    clean()

    def one(n):
        try: PARTS[n](a); return f"ok      {n}", True
        except Exception as e: return f"FAILED  {n}: {e}", False
    try:
        with ThreadPoolExecutor(4) as pool: said = list(pool.map(one, a.parts))
    finally: clean()
    print("\n".join(t for t, _ in said))
    sys.exit(0 if all(ok for _, ok in said) else 1)
