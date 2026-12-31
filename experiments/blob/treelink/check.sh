#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp treelink/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" treelink/src/lib.rt' EXIT
    sed -i 's/true,[*]dir,[*]oid/true,!*dir,*oid/' treelink/src/lib.rt
    if cmp -s treelink/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //treelink:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //treelink:treelink failed' "$work/result"
    grep -Fq 'specs.exact' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects inverting the directory flag"
    exit
fi
bash /tmp/build.sh //treelink:candidate //looseread:candidate
sha256sum build/rattle /git/git {blob,frames,unframe,loosepath,looseread,trees,treelink}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    looseread/{main.rs,read.py} treelink/{main.rs,resolve.py,test.py,check.sh} \
    bazel-bin/{treelink,looseread}/{candidate,candidate.verdict} bazel-bin/treelink/treelink.theorem
for p in treelink looseread; do
    mkdir "$work/$p"
    cp bazel-bin/$p/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/$p/candidate.verdict
    echo "PASS $p executable matches its verdict"
done
cp treelink/{resolve.py,test.py} "$work/treelink/"
cp looseread/read.py "$work/looseread/"
cd "$work/treelink"
python3 -u test.py
