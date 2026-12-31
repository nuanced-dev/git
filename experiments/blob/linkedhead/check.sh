#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkedhead/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkedhead/src/lib.rt' EXIT
    sed -i 's/same(head,reference)/true/' linkedhead/src/lib.rt
    if cmp -s linkedhead/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkedhead:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkedhead:linkedhead failed' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects ignoring detached HEAD equality"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //linkedhead:candidate
fi
sha256sum build/rattle /git/git {loosepath,blob,directref,headref,currentbranch,linkedbranch,linkedstage,linkedhead}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} linkedhead/{main.rs,cli.py,test.py,check.sh} bazel-bin/linkedhead/{candidate,candidate.verdict,linkedhead.theorem}
cp bazel-bin/linkedhead/candidate linkedhead/{cli.py,test.py} "$work/"
cmp "$work/candidate" bazel-bin/linkedhead/candidate.verdict
echo "PASS linkedhead executable matches its verdict"
cd "$work"
python3 -Bu test.py
