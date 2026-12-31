#!/usr/bin/env bash
# Our own service against the real Hero: its commands, its life and end, its screens, and changing the program while
# services run. First: make build. It only touches the service blood_proc, never the hero_proc of this Hero.
# life.py leaves blood_proc without rows. Parts may be named: run.sh commands callers through_router life happ swap
set -uo pipefail
cd "$(dirname "$0")"
bin=../target/hproc
bad=0
code() { local c=0; "$bin" "$@" >/dev/null 2>&1 || c=$?; echo $c; }
is() { if [ "$2" = "$3" ]; then echo "ok      $1"; else echo "WRONG   $1: $2, not $3"; bad=1; fi; }

commands() {
    is "a wrong command" "$(code --nonsense)" 2
    is "a wrong option of the server" "$(code --server --nonsense)" 2
    is "who it is" "$(code --version)" 0
    is "what is in it" "$($bin --meta | python3 -c 'import json,sys; print(len(json.load(sys.stdin)) > 0)')" True
    if [ "$(uname -s)" = Linux ]; then
        is "a unit for systemd" "$($bin --print-systemd-unit=system | grep -c '^ExecStart=/.* --server$')" 1
        is "a unit of nobody" "$(code --print-systemd-unit=nobody)" 2
    else is "no systemd here" "$(code --print-systemd-unit)" 1; fi
    is "rows that are not there" "$(code --try-rows=../target/none)" 1
    is "a file that is not a database" "$(code --try-rows=run.sh)" 1
    is "it answers" "$(code system ping)" 0
}
part() { case $1 in commands) commands ;; *) python3 "$1.py" || bad=1 ;; esac; }

parts=("$@"); [ $# -gt 0 ] || parts=(commands callers through_router swap happ life)
for p in "${parts[@]}"; do echo "== $p"; part "$p"; done
[ $bad = 0 ] && echo "all good" || echo "something is WRONG"
exit $bad
