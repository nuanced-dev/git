#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp indexsequence/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" indexsequence/src/lib.rt' EXIT
    sed -i 's/!= std::cmp::Ordering::Less/== std::cmp::Ordering::Greater/' indexsequence/src/lib.rt
    if cmp -s indexsequence/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //indexsequence:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //indexsequence:indexsequence failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.ordered' "$work/result"
    echo "PASS proof rejects allowing equal adjacent paths"
    exit
fi
bash /tmp/build.sh //indexsequence:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexencode,indexsequence}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexsequence/{main.rs,test.py,check.sh} bazel-bin/indexsequence/{candidate,candidate.verdict,indexsequence.theorem}
cp bazel-bin/indexsequence/candidate indexsequence/test.py "$work/"
cmp "$work/candidate" bazel-bin/indexsequence/candidate.verdict
echo "PASS tested executable matches its verdict"
cd "$work"
python3 -u test.py
