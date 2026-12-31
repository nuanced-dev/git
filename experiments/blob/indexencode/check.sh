#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp indexencode/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" indexencode/src/lib.rt' EXIT
    sed -i 's/129,164/129,165/' indexencode/src/lib.rt
    if cmp -s indexencode/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //indexencode:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //indexencode:indexencode failed' "$work/result"
    grep -Fq 'specs.entry' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects writing an incorrect mode"
    exit
fi
bash /tmp/build.sh //indexencode:candidate //indexentry:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexencode}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexentry/main.rs bazel-bin/indexentry/{candidate,candidate.verdict,indexentry.theorem} indexencode/{main.rs,test.py,check.sh} bazel-bin/indexencode/{candidate,candidate.verdict,indexencode.theorem}
cp bazel-bin/indexentry/candidate "$work/reader"
cmp "$work/reader" bazel-bin/indexentry/candidate.verdict
cp bazel-bin/indexencode/candidate indexencode/test.py "$work/"
cmp "$work/candidate" bazel-bin/indexencode/candidate.verdict
echo "PASS both tested executables match their verdicts"
cd "$work"
python3 -u test.py
