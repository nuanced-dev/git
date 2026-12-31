#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp headref/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" headref/src/lib.rt' EXIT
    sed -i 's/found,true,name/found,false,name/' headref/src/lib.rt
    if cmp -s headref/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //headref:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //headref:headref failed' "$work/result"
    grep -Fq 'specs.symbolic' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects tagging the branch as a detached ID"
    exit
fi
bash /tmp/build.sh //headref:candidate //directref:candidate //looseread:candidate
sha256sum build/rattle /git/git {blob,frames,unframe,loosepath,looseread,directref,headref}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    looseread/{main.rs,read.py} directref/{main.rs,branch.py} headref/{main.rs,head.py,test.py,check.sh} \
    bazel-bin/{headref,directref,looseread}/{candidate,candidate.verdict} bazel-bin/headref/headref.theorem
for p in headref directref looseread; do
    mkdir "$work/$p"
    cp bazel-bin/$p/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/$p/candidate.verdict
    echo "PASS $p executable matches its verdict"
done
cp directref/branch.py "$work/directref/"
cp headref/{head.py,test.py} "$work/headref/"
cp looseread/read.py "$work/looseread/"
cd "$work/headref"
python3 -u test.py
