#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp indexentry/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" indexentry/src/lib.rt' EXIT
    sed -i 's/129,164/129,165/' indexentry/src/lib.rt
    if cmp -s indexentry/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //indexentry:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //indexentry:indexentry failed' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects accepting an incorrect mode"
    exit
fi
bash /tmp/build.sh //indexentry:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexentry/{main.rs,test.py,check.sh} bazel-bin/indexentry/{candidate,candidate.verdict,indexentry.theorem}
cp bazel-bin/indexentry/candidate indexentry/test.py "$work/"
cmp "$work/candidate" bazel-bin/indexentry/candidate.verdict
echo "PASS tested executable matches its verdict"
cd "$work"
python3 -u test.py
