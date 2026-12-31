#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp treewrite/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" treewrite/src/lib.rt' EXIT
    sed -i 's/!valid || //' treewrite/src/lib.rt
    if cmp -s treewrite/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //treewrite:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //treewrite:treewrite failed' "$work/result"
    grep -Fq 'specs.allowed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects ignoring the tree decoder result"
    exit
fi
bash /tmp/build.sh //treewrite:candidate //loosewrite:candidate //looseread:candidate
sha256sum build/rattle /git/git {blob,frames,unframe,loosepath,looseread,loosewrite,trees,treewrite}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    looseread/{main.rs,read.py} loosewrite/{main.rs,write.py} treewrite/{main.rs,test.py,check.sh} \
    bazel-bin/{treewrite,loosewrite,looseread}/{candidate,candidate.verdict} bazel-bin/treewrite/treewrite.theorem
for p in treewrite loosewrite looseread; do
    mkdir "$work/$p"
    cp bazel-bin/$p/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/$p/candidate.verdict
    echo "PASS $p executable matches its verdict"
done
cp loosewrite/write.py "$work/loosewrite/"
cp loosewrite/write.py treewrite/test.py "$work/treewrite/"
cp looseread/read.py "$work/looseread/"
cd "$work/treewrite"
python3 -u test.py
