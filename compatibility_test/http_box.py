"""The HTTP socket of Rust and Blood in one container: for a Hero whose own hero_proc is Blood already. The Rust program is the one
that `make take-over` kept, or RUST_HERO_PROC."""
import os, pathlib, subprocess, sys, time

H = pathlib.Path.home()
R = pathlib.Path(__file__).resolve().parent.parent
B = "test_blood_proc_http"
RUST = os.environ.get("RUST_HERO_PROC", H / "hero/var/hero_proc_rust/hero_proc")
f = R / "target/box_http"
f.mkdir(parents=True, exist_ok=True)
for n, p in (("hero_proc", RUST), ("hproc", R / "target/hproc"), ("hero_router", H / "hero/bin/hero_router")):
    subprocess.run(["cp", str(p), str(f / n)], check=True)
subprocess.run(["podman", "rm", "-f", "-t", "0", B], capture_output=True)
subprocess.run(["podman", "run", "-d", "--rm", "--name", B, "--network", "none", "-v", f"{f}:/opt/box:ro", "--user", "hero", "localhost/test_communicator_box:1", "sleep", "300"], check=True, capture_output=True)
try:
    for p in ("hero_proc", "hproc", "hero_router"):
        subprocess.run(["podman", "exec", B, "bash", "-c", f"cd; export PATH=/opt/box:$PATH; setsid {p} --server > ~/{p}.log 2>&1 < /dev/null &"], check=True)
    time.sleep(3)
    code = subprocess.run([sys.executable, str(R / "compatibility_test/http_socket.py")], env={**os.environ, "HERO_BOX": B}).returncode
finally:
    subprocess.run(["podman", "rm", "-f", "-t", "0", B], capture_output=True)
sys.exit(code)
