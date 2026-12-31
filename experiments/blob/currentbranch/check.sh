#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp currentbranch/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" currentbranch/src/lib.rt' EXIT
    sed -i 's/split_at(16)/split_at(15)/' currentbranch/src/lib.rt
    if cmp -s currentbranch/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //currentbranch:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //currentbranch:currentbranch failed' "$work/result"
    grep -Fq 'specs.row' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects a leading slash in the branch name"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //currentbranch:candidate
fi
sha256sum build/rattle /git/git {loosepath,blob,directref,headref,currentbranch}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} currentbranch/{main.rs,cli.py,test.py,check.sh} bazel-bin/currentbranch/{candidate,candidate.verdict,currentbranch.theorem}
cp bazel-bin/currentbranch/candidate currentbranch/{cli.py,test.py} "$work/"
cmp "$work/candidate" bazel-bin/currentbranch/candidate.verdict
echo "PASS currentbranch executable matches its verdict"
cd "$work"
python3 -Bu test.py
