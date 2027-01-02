#!/usr/bin/env bash
# Services that sleep and wake, with an hproc of its own in each box: about a minute
set -e
cd "$(dirname "$0")/.."
blood build test_nap.main -o target/test_nap
[ -x target/hproc_before ] || cp ~/hero/bin/hproc target/hproc_before
integration_tests/e2e/sleep/by_hand.sh ${NAPS:-}
