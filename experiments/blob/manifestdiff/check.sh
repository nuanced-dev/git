#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp manifestdiff/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" manifestdiff/src/lib.rt' EXIT
    sed -i 's/same(b,c)/true/' manifestdiff/src/lib.rt
    if cmp -s manifestdiff/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //manifestdiff:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //manifestdiff:manifestdiff failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.exact' "$work/result"
    echo "PASS proof rejects treating every file as unchanged"
    exit
fi
bash /tmp/build.sh //manifestdiff:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry,frames,addfile,rebuild,manifestdiff}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} manifestdiff/{check.sh,main.rs,test.py}
sha256sum bazel-bin/manifestdiff/{candidate,candidate.verdict,manifestdiff.theorem}
cp bazel-bin/manifestdiff/candidate manifestdiff/test.py "$work/"
cmp "$work/candidate" bazel-bin/manifestdiff/candidate.verdict
echo "PASS executable matches its verdict"
cd "$work"
python3 -u test.py
