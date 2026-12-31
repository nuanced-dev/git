#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp loosewrite/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" loosewrite/src/lib.rt' EXIT
    sed -i 's/!same(old,raw)/old.len() != raw.len()/' loosewrite/src/lib.rt
    if cmp -s loosewrite/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //loosewrite:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //loosewrite:loosewrite failed' "$work/result"
    grep -Fq 'specs.allowed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects comparing lengths alone"
    exit
fi
bash /tmp/build.sh //loosewrite:candidate //looseread:candidate
sha256sum build/rattle /git/git {blob,frames,unframe,loosepath,looseread,loosewrite}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    looseread/{main.rs,read.py} loosewrite/{main.rs,write.py,test.py,check.sh} \
    bazel-bin/{loosewrite,looseread}/{candidate,candidate.verdict} bazel-bin/loosewrite/loosewrite.theorem
for p in loosewrite looseread; do
    mkdir "$work/$p"
    cp bazel-bin/$p/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/$p/candidate.verdict
    echo "PASS $p executable matches its Rattle verdict"
done
cp loosewrite/{test.py,write.py} "$work/loosewrite/"
cp looseread/read.py "$work/looseread/"
cd "$work/loosewrite"
python3 -u test.py
