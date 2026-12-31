#!/usr/bin/env bash
# The same calls to hero_proc in Rust and to blood_proc, answer by answer. Both must run here. Only things named test_ are
# made, and they are taken away again. Parts may be named: run.sh jobs runs
# A line that differs must be one of those in docs/blood_proc_manual, "Blood and Rust".
set -uo pipefail
cd "$(dirname "$0")"
# macOS has no `timeout`.
command -v timeout > /dev/null || timeout() { perl -e 'alarm shift; exec @ARGV or exit 127' "$@"; }
parts=("$@"); [ $# -gt 0 ] || parts=(jobs runs services logs streams pty terminal ssh commands http_box)
bad=0
for p in "${parts[@]}"; do
    out=$(timeout 300 python3 "$p.py" 2>&1); code=$?
    echo "$p: $(tail -1 <<<"$out")"
    if [ $code -ne 0 ]; then bad=1; echo "$out" | tail -40 | sed 's/^/    /'; fi
done
exit $bad
