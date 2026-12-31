#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp indexwrite/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" indexwrite/src/lib.rt' EXIT
    sed -i 's/xs.len() > 128/xs.len() > 127/' indexwrite/src/lib.rt
    if cmp -s indexwrite/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //indexwrite:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //indexwrite:indexwrite failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    echo "PASS proof rejects excluding the 128th entry"
    exit
fi
bash /tmp/build.sh //indexwrite:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexencode,indexsequence,indexpaths,indexwrite}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexwrite/{main.rs,emit.py,test.py,check.sh} bazel-bin/indexwrite/{candidate,candidate.verdict,indexwrite.theorem}
cp bazel-bin/indexwrite/candidate indexwrite/{emit.py,test.py} "$work/"
cmp "$work/candidate" bazel-bin/indexwrite/candidate.verdict
echo "PASS tested executable matches its verdict"
cd "$work"
python3 -u test.py
