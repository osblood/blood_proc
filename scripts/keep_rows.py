#!/usr/bin/env python3
"""A whole copy of a database that is in use: keep_rows.py FROM TO. `make take-over` calls it. It only reads FROM, and only the owner may read TO."""
import os, pathlib, sqlite3, sys

source, to = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2])
os.umask(0o077)
new = to.with_name(to.name + ".new")
new.unlink(missing_ok=True)
old, copy = sqlite3.connect(f"{source.as_uri()}?mode=ro", uri=True), sqlite3.connect(new)
old.backup(copy)
good = copy.execute("PRAGMA integrity_check").fetchone()[0]
copy.close()
old.close()
if good != "ok":
    sys.exit(f"the copy of {source} is not whole: {good}")
new.replace(to)
