#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp indexfile/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" indexfile/src/lib.rt' EXIT
    sed -i 's/!same(trailer/same(trailer/' indexfile/src/lib.rt
    if cmp -s indexfile/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //indexfile:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //indexfile:indexfile failed' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects inverting trailer equality"
    exit
fi
bash /tmp/build.sh //indexfile:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexfile}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexfile/{main.rs,verify.py,test.py,check.sh} bazel-bin/indexfile/{candidate,candidate.verdict,indexfile.theorem}
cp bazel-bin/indexfile/candidate indexfile/{verify.py,test.py} "$work/"
cmp "$work/candidate" bazel-bin/indexfile/candidate.verdict
echo "PASS tested executable matches its verdict"
cd "$work"
python3 -u test.py
