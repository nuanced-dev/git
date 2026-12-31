#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp subtreecheck/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" subtreecheck/src/lib.rt' EXIT
    sed -i 's/kind == 1 && //' subtreecheck/src/lib.rt
    if cmp -s subtreecheck/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //subtreecheck:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //subtreecheck:subtreecheck failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    echo "PASS proof rejects accepting non-tree objects"
    exit
fi
bash /tmp/build.sh //subtreecheck:candidate
sha256sum build/rattle /git/git {blob,loosepath,oidcodec,trees,treesnapshot,frames,unframe,looseread,subtreecheck}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} looseread/read.py subtreecheck/{test.py,check.sh}
p=subtreecheck
mkdir "$work/$p"
sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
cp bazel-bin/"$p"/candidate "$work/$p/"
cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
echo "PASS tested executable matches its verdict"
cp looseread/read.py "$work/$p/"
cp subtreecheck/test.py "$work/subtreecheck/"
cd "$work/subtreecheck"
python3 -u test.py
