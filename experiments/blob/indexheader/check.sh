#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp indexheader/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" indexheader/src/lib.rt' EXIT
    sed -i 's/0,0,0,2,/0,0,0,3,/' indexheader/src/lib.rt
    if cmp -s indexheader/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //indexheader:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //indexheader:indexheader failed' "$work/result"
    grep -Fq 'specs.header' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects emitting version 3 instead of 2"
    exit
fi
bash /tmp/build.sh //indexheader:candidate
sha256sum build/rattle /git/git indexheader/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexheader/{main.rs,test.py,check.sh} bazel-bin/indexheader/{candidate,candidate.verdict,indexheader.theorem}
cp bazel-bin/indexheader/candidate indexheader/test.py "$work/"
cmp "$work/candidate" bazel-bin/indexheader/candidate.verdict
echo "PASS tested executable matches its verdict"
cd "$work"
python3 -u test.py
