#!/usr/bin/env bash
# whole.py in a box: whole.sh whole|logs [APP...]. The apps come from target/ of their repos, so build those first.
set -uo pipefail
cd "$(dirname "$0")"
root=$(realpath ../../..)
code=$(realpath "$root/..")
what=${1:-whole}; shift || true
[ $# -gt 0 ] || set -- hrouter hreflex
mounts=()
declare -A home=([hrouter]=router [hreflex]=reflex [hplanner]=planner [hbiz]=business [hbuilder]=builder [hbuildmaster]=buildmaster [hfoundry]=foundry [hcommunicator]=communicator [haibroker]=aibroker
    [hpub]=publisher [hagent]=agent [hsal]=system_sal [hembed]=embedder [hboard]=whiteboard [hvoice]=voice [hfreeflow]=freeflow [hacp]=acp [hcode]=code [hdocs]=doc_generator [hlab]=lab [hdb]=db [hindex]=indexer
    [hfinder]=finder [hoffice]=office [hvector]=vector [hcad]=cad [hphoto]=photo [hfilm]=film [hmusic]=music [hvideo]=video_director [hproxy]=proxy [hvideoconf]=videoconf)
for a in "$@"; do
    f="$code/blood_${home[$a]}/target/$a"
    [ -x "$f" ] || { echo "not built: $f"; exit 1; }
    mounts+=(-v "$f:/opt/hero/bin/$a:ro")
done
podman run --rm --init --name "test_hproc_whole_${what}_$$" --network none --cpus 6 --memory 6g --user hero -w /home/hero -e HOME=/home/hero -e USER=hero -e PATH=/opt/hero/bin:/usr/bin:/bin -e PYTHONPATH=/opt \
    -v "$root/target/hproc:/opt/hero/bin/hproc:ro" -v "$root/target/test_nap:/opt/hero/bin/test_nap:ro" -v "$PWD/nap.py:/opt/nap.py:ro" -v "$PWD/whole.py:/opt/whole.py:ro" \
    -v /usr/bin/python3.12:/usr/bin/python3:ro -v /usr/lib/python3.12:/usr/lib/python3.12:ro -v /lib/x86_64-linux-gnu/libexpat.so.1:/lib/x86_64-linux-gnu/libexpat.so.1:ro \
    "${mounts[@]}" localhost/test_communicator_box:1 python3 /opt/whole.py "$what" "$@"
