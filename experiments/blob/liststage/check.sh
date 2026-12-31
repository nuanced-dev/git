#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp liststage/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" liststage/src/lib.rt' EXIT
    sed -i 's/32,48,9/32,49,9/' liststage/src/lib.rt
    if cmp -s liststage/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //liststage:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //liststage:liststage failed' "$work/result"
    grep -Fq 'specs.header' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects stage 1 instead of stage 0"
    exit
fi
bash /tmp/build.sh //liststage:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexfile,oidcodec,liststage}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexfile/verify.py liststage/{main.rs,cli.py,test.py,check.sh} bazel-bin/liststage/{candidate,candidate.verdict,liststage.theorem}
mkdir "$work/liststage" "$work/indexfile"
cp indexfile/verify.py "$work/indexfile/"
work="$work/liststage"
cp bazel-bin/liststage/candidate liststage/{cli.py,test.py} "$work/"
cmp "$work/candidate" bazel-bin/liststage/candidate.verdict
echo "PASS tested executable matches its verdict"
cd "$work"
python3 -u test.py
