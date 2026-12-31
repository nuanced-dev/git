#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp indexrecords/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" indexrecords/src/lib.rt' EXIT
    sed -i 's/Ordering::Less/Ordering::Greater/' indexrecords/src/lib.rt
    if cmp -s indexrecords/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //indexrecords:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //indexrecords:indexrecords failed' "$work/result"
    grep -Fq 'specs.ordered' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects reversing the path comparison"
    exit
fi
bash /tmp/build.sh //indexrecords:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexrecords/{main.rs,test.py,check.sh} bazel-bin/indexrecords/{candidate,candidate.verdict,indexrecords.theorem}
cp bazel-bin/indexrecords/candidate indexrecords/test.py "$work/"
cmp "$work/candidate" bazel-bin/indexrecords/candidate.verdict
echo "PASS tested executable matches its verdict"
cd "$work"
python3 -u test.py
