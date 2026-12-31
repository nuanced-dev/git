#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp commitwrite/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" commitwrite/src/lib.rt' EXIT
    sed -i 's/!valid || //' commitwrite/src/lib.rt
    if cmp -s commitwrite/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //commitwrite:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //commitwrite:commitwrite failed' "$work/result"
    grep -Fq 'specs.allowed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects ignoring the commit decoder result"
    exit
fi
bash /tmp/build.sh //commitwrite:candidate //treewrite:candidate //loosewrite:candidate //looseread:candidate
sha256sum build/rattle /git/git {blob,frames,unframe,loosepath,looseread,loosewrite,trees,treewrite,commits,commitwrite}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    looseread/{main.rs,read.py} loosewrite/{main.rs,write.py} treewrite/main.rs commitwrite/{main.rs,test.py,check.sh} \
    bazel-bin/{commitwrite,treewrite,loosewrite,looseread}/{candidate,candidate.verdict} bazel-bin/commitwrite/commitwrite.theorem
for p in commitwrite treewrite loosewrite looseread; do
    mkdir "$work/$p"
    cp bazel-bin/$p/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/$p/candidate.verdict
    echo "PASS $p executable matches its verdict"
done
cp loosewrite/write.py "$work/loosewrite/"
cp loosewrite/write.py "$work/treewrite/"
cp loosewrite/write.py commitwrite/test.py "$work/commitwrite/"
cp looseread/read.py "$work/looseread/"
cd "$work/commitwrite"
python3 -u test.py
