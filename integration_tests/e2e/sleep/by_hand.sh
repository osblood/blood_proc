#!/usr/bin/env bash
# The groups of nap.py, each in a box of its own, all at the same time: by_hand.sh [GROUP...]. First: make build-nap.
set -uo pipefail
cd "$(dirname "$0")"
root=$(realpath ../../..)
[ $# -gt 0 ] || set -- basic race faults killed time_up time_off choices many more full before
one() {
    local more=()
    [ "$1" != full ] || more=(--tmpfs /home/hero/hero:size=40m,mode=777)
    # An hproc from before services could sleep (2 January 2027): another one with BEFORE=FILE.
    [ "$1" != before ] || more=(-v "${BEFORE:-$root/target/hproc_before}:/opt/hero/bin/hproc_before:ro")
    podman run --rm --init --name "test_hproc_nap_$1" --network none --cpus 4 --memory 2g --user hero -w /home/hero -e HOME=/home/hero -e USER=hero -e PATH=/opt/hero/bin:/usr/bin:/bin \
        -v "$root/target/hproc:/opt/hero/bin/hproc:ro" -v "$root/target/test_nap:/opt/hero/bin/test_nap:ro" -v "$PWD/nap.py:/opt/nap.py:ro" \
        -v /usr/bin/python3.12:/usr/bin/python3:ro -v /usr/lib/python3.12:/usr/lib/python3.12:ro -v /lib/x86_64-linux-gnu/libexpat.so.1:/lib/x86_64-linux-gnu/libexpat.so.1:ro \
        "${more[@]}" localhost/test_communicator_box:1 python3 /opt/nap.py "$1" > "$root/target/nap_$1.log" 2>&1
}
declare -A of
for g in "$@"; do one "$g" & of[$g]=$!; done
bad=0
for g in "$@"; do wait "${of[$g]}" || bad=1; echo "== $g"; cat "$root/target/nap_$g.log"; done
[ $bad = 0 ] && echo "all good" || echo "something is WRONG"
exit $bad
