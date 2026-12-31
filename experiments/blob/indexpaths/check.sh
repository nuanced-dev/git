#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp indexpaths/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" indexpaths/src/lib.rt' EXIT
    sed -i 's/ && against(p,tail)//' indexpaths/src/lib.rt
    if cmp -s indexpaths/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //indexpaths:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //indexpaths:indexpaths failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.against' "$work/result"
    echo "PASS proof rejects checking only adjacent names"
    exit
fi
bash /tmp/build.sh //indexpaths:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexencode,indexsequence,indexpaths}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexpaths/{main.rs,test.py,check.sh} bazel-bin/indexpaths/{candidate,candidate.verdict,indexpaths.theorem}
cp bazel-bin/indexpaths/candidate indexpaths/test.py "$work/"
cmp "$work/candidate" bazel-bin/indexpaths/candidate.verdict
echo "PASS tested executable matches its verdict"
cd "$work"
python3 -u test.py
