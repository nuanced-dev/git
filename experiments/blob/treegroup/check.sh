#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp treegroup/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" treegroup/src/lib.rt' EXIT
    sed -i 's/ || !same(n,name)//' treegroup/src/lib.rt
    if cmp -s treegroup/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //treegroup:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //treegroup:treegroup failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.run' "$work/result"
    echo "PASS proof rejects merging distinct directory names"
    exit
fi
bash /tmp/build.sh //treegroup:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexencode,indexsequence,indexpaths,treegroup}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    treegroup/{main.rs,test.py,check.sh} bazel-bin/treegroup/{candidate,candidate.verdict,treegroup.theorem}
cp bazel-bin/treegroup/candidate treegroup/test.py "$work/"
cmp "$work/candidate" bazel-bin/treegroup/candidate.verdict
echo "PASS tested executable matches its verdict"
cd "$work"
python3 -u test.py
