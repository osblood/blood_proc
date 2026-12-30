"""A live stream over HTTP, through hero_router, as a screen reads it."""
import json, os, pathlib, subprocess, threading

router = pathlib.Path(os.environ.get("PATH_SOCKETS", pathlib.Path.home() / "hero/var/sockets")) / "local/hero_router/rpc.sock"


class Stream(threading.Thread):
    """Reads one stream until it ends."""

    def __init__(self, s, path, seconds=15):
        # Without it both would say nothing, and that looks the same.
        if not router.exists():
            raise SystemExit(f"no hero_router on {router}")
        super().__init__(daemon=True)
        self.events = []
        self.curl = subprocess.Popen(["curl", "-sN", "--max-time", str(seconds), "--unix-socket", router, f"http://x/local/{s}/{path}"], stdout=subprocess.PIPE, text=True)
        self.start()

    def run(self):
        name, data = "", ""
        for line in self.curl.stdout:
            line = line.rstrip("\n")
            if line.startswith("event:"):
                name = line[6:].strip()
            elif line.startswith("data:"):
                data += line[5:].strip()
            elif not line and (name or data):
                self.events.append((name, json.loads(data) if data[:1] == "{" else data))
                name, data = "", ""
