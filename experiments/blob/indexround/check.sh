#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp indexround/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" indexround/src/lib.rt' EXIT
    sed -i 's/split_at_mut(a.len())/split_at_mut(b.len())/;s/first.copy_from_slice(a)/first.copy_from_slice(b)/;s/last.copy_from_slice(b)/last.copy_from_slice(a)/' indexround/src/lib.rt
    if cmp -s indexround/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //indexround:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //indexround:indexround failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'a.now ++ b.now' "$work/result"
    echo "PASS proof rejects putting the suffix before the entry"
    exit
fi
bash /tmp/build.sh //indexround:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexencode,indexround}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexround/{main.rs,test.py,check.sh} bazel-bin/indexround/{candidate,candidate.verdict,indexround.theorem}
cp bazel-bin/indexround/candidate indexround/test.py "$work/"
cmp "$work/candidate" bazel-bin/indexround/candidate.verdict
echo "PASS tested executable matches its verdict"
cd "$work"
python3 -u test.py
