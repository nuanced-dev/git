#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp batchcheck/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" batchcheck/src/lib.rt' EXIT
    sed -i 's/ && keep(ys,es,xs)//' batchcheck/src/lib.rt
    if cmp -s batchcheck/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //batchcheck:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //batchcheck:batchcheck failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    echo "PASS proof rejects omission of the reverse preservation check"
    exit
fi
bash /tmp/build.sh //batchcheck:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexencode,indexsequence,indexpaths,oidcodec,indexlookup,frames,addfile,stagebatch,batchcheck}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} batchcheck/{main.rs,test.py,check.sh}
sha256sum bazel-bin/batchcheck/{candidate,candidate.verdict,batchcheck.theorem}
cp bazel-bin/batchcheck/candidate "$work/"
cmp "$work/candidate" bazel-bin/batchcheck/candidate.verdict
echo "PASS tested checker matches its verdict"
cp batchcheck/test.py "$work/"
cd "$work"
python3 -u test.py
