#!/usr/bin/env bash
# Make it the supervisor of this Hero, or bring a new version of it, while all services run on. A Rust one and a copy of its rows are kept
set -e
cd "$(dirname "$0")/.."
bin=${PATH_BIN:-$HOME/hero/bin}
test -x $bin/hproc -o -x $bin/hero_proc
mkdir -p $HOME/hero/var/hero_proc_rust
chmod 700 $HOME/hero/var/hero_proc_rust
# Only what Rust left is kept: a later time does not write over it. The rows hold private keys, so only the owner may read them.
(
    set +e
    [ ! -x $bin/hero_proc ] || $bin/hero_proc --help 2>&1 | grep -q "written in Blood" || {
        cp -p $bin/hero_proc $HOME/hero/var/hero_proc_rust/hero_proc && python3 scripts/keep_rows.py $HOME/hero/var/hero_proc.db $HOME/hero/var/hero_proc_rust/hero_proc.db
    }
)
# There is no way back by itself after the change, so first: can it read these rows? The Rust one does not ask.
python3 scripts/keep_rows.py $HOME/hero/var/hero_proc.db $HOME/hero/var/hero_proc_rust/try.db
(
    set +e
    target/hproc --try-rows=$HOME/hero/var/hero_proc_rust/try.db
    code=$?
    rm -f $HOME/hero/var/hero_proc_rust/try.db*
    exit $code
)
# Its file had the name hero_proc before January 2027. The server that runs follows its file when that is moved.
[ ! -x $bin/hero_proc ] || [ -x $bin/hproc ] || mv $bin/hero_proc $bin/hproc
cp target/hproc $bin/hproc.new
mv -f $bin/hproc.new $bin/hproc
$bin/hproc --upgrade=hero_proc
