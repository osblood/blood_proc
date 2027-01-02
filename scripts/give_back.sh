#!/usr/bin/env bash
# Put the kept Rust program back, on the rows as they are now, while all services run on
set -e
cd "$(dirname "$0")/.."
bin=${PATH_BIN:-$HOME/hero/bin}
test -x $HOME/hero/var/hero_proc_rust/hero_proc
mv $bin/hproc $bin/hero_proc
cp -p $HOME/hero/var/hero_proc_rust/hero_proc $bin/hero_proc.new
mv -f $bin/hero_proc.new $bin/hero_proc
target/hproc --upgrade=hero_proc
