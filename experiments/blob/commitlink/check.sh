#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp commitlink/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" commitlink/src/lib.rt' EXIT
    sed -i 's/!q.is_empty(),2,q/!q.is_empty(),2,p/' commitlink/src/lib.rt
    if cmp -s commitlink/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //commitlink:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //commitlink:commitlink failed' "$work/result"
    grep -Fq 'specs.target' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects substituting the first parent for the second"
    exit
fi
bash /tmp/build.sh //commitlink:candidate //looseread:candidate
sha256sum build/rattle /git/git {blob,frames,unframe,loosepath,looseread,commits,commitlink}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    looseread/{main.rs,read.py} commitlink/{main.rs,resolve.py,test.py,check.sh} \
    bazel-bin/{commitlink,looseread}/{candidate,candidate.verdict} bazel-bin/commitlink/commitlink.theorem
for p in commitlink looseread; do
    mkdir "$work/$p"
    cp bazel-bin/$p/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/$p/candidate.verdict
    echo "PASS $p executable matches its verdict"
done
cp commitlink/{resolve.py,test.py} "$work/commitlink/"
cp looseread/read.py "$work/looseread/"
cd "$work/commitlink"
python3 -u test.py
