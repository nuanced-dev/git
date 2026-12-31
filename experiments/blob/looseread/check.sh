#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp looseread/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" looseread/src/lib.rt' EXIT
    sed -i 's/ && same(digest,id)//' looseread/src/lib.rt
    if cmp -s looseread/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //looseread:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //looseread:looseread failed' "$work/result"
    grep -Fq 'specs.matches' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects omitting digest equality"
    exit
fi
bash /tmp/build.sh //looseread:candidate
sha256sum build/rattle /git/git {blob,frames,unframe,loosepath,looseread}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    looseread/{main.rs,read.py,test.py,check.sh} bazel-bin/looseread/{candidate,candidate.verdict,looseread.theorem}
cp bazel-bin/looseread/candidate looseread/{test.py,read.py} "$work/"
cmp "$work/candidate" bazel-bin/looseread/candidate.verdict
echo "PASS loose reader executable matches the Rattle verdict"
cd "$work"
python3 -u test.py
