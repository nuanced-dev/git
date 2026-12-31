#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp directref/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" directref/src/lib.rt' EXIT
    sed -i 's/lf != 10/lf != 13/' directref/src/lib.rt
    if cmp -s directref/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //directref:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //directref:directref failed' "$work/result"
    grep -Fq 'specs.canonical' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects accepting CR instead of LF"
    exit
fi
bash /tmp/build.sh //directref:candidate //looseread:candidate
sha256sum build/rattle /git/git {blob,frames,unframe,loosepath,looseread,directref}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    looseread/{main.rs,read.py} directref/{main.rs,branch.py,test.py,check.sh} \
    bazel-bin/{directref,looseread}/{candidate,candidate.verdict} bazel-bin/directref/directref.theorem
for p in directref looseread; do
    mkdir "$work/$p"
    cp bazel-bin/$p/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/$p/candidate.verdict
    echo "PASS $p executable matches its verdict"
done
cp directref/{branch.py,test.py} "$work/directref/"
cp looseread/read.py "$work/looseread/"
cd "$work/directref"
python3 -u test.py
