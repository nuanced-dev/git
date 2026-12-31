#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp oidcodec/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" oidcodec/src/lib.rt' EXIT
    sed -i 's/87+n/86+n/' oidcodec/src/lib.rt
    if cmp -s oidcodec/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //oidcodec:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //oidcodec:oidcodec failed' "$work/result"
    grep -Fq 'specs.digit' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects shifting hexadecimal letters by one"
    exit
fi
bash /tmp/build.sh //oidcodec:candidate
sha256sum build/rattle /git/git {loosepath,oidcodec}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    oidcodec/{main.rs,test.py,check.sh} bazel-bin/oidcodec/{candidate,candidate.verdict,oidcodec.theorem}
cp bazel-bin/oidcodec/candidate oidcodec/test.py "$work/"
cmp "$work/candidate" bazel-bin/oidcodec/candidate.verdict
echo "PASS tested executable matches its verdict"
cd "$work"
python3 -u test.py
