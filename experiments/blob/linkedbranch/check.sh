#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkedbranch/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkedbranch/src/lib.rt' EXIT
    sed -i 's/line(back,marker)/true/' linkedbranch/src/lib.rt
    if cmp -s linkedbranch/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkedbranch:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkedbranch:linkedbranch failed' "$work/result"
    grep -Fq 'specs.linked' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects ignoring the backlink"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //linkedbranch:candidate
fi
sha256sum build/rattle /git/git {loosepath,blob,directref,headref,currentbranch,linkedbranch}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} linkedbranch/{main.rs,cli.py,test.py,check.sh} bazel-bin/linkedbranch/{candidate,candidate.verdict,linkedbranch.theorem}
cp bazel-bin/linkedbranch/candidate linkedbranch/{cli.py,test.py} "$work/"
cmp "$work/candidate" bazel-bin/linkedbranch/candidate.verdict
echo "PASS linkedbranch executable matches its verdict"
cd "$work"
python3 -Bu test.py
