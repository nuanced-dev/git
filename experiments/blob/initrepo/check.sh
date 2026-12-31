#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp initrepo/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" initrepo/src/lib.rt' EXIT
    sed -i 's/refs\/heads/refs\/headz/' initrepo/src/lib.rt
    if cmp -s initrepo/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //initrepo:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //initrepo:initrepo failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.attached' "$work/result"
    echo "PASS proof rejects changing the HEAD namespace"
    exit
fi
bash /tmp/build.sh //initrepo:candidate
sha256sum build/rattle /git/git {blob,loosepath,directref,headref,initrepo}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    initrepo/{main.rs,init.py,test.py,check.sh} bazel-bin/initrepo/{candidate,candidate.verdict,initrepo.theorem}
cp bazel-bin/initrepo/candidate initrepo/{init.py,test.py} "$work/"
cmp "$work/candidate" bazel-bin/initrepo/candidate.verdict
echo "PASS tested executable matches its verdict"
cd "$work"
python3 -u test.py
