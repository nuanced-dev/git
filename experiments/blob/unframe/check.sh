#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp unframe/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" unframe/src/lib.rt' EXIT
    sed -i 's/(same(canonical,x),k,b)/(true,k,b)/' unframe/src/lib.rt
    if cmp -s unframe/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //unframe:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //unframe:unframe failed' "$work/result"
    grep -Fq 'specs.frame' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects skipping the canonical byte comparison"
    exit
fi
bash /tmp/build.sh //unframe:candidate //frames:candidate
sha256sum build/rattle /git/git {blob,frames,unframe}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    {frames,unframe}/{main.rs,test.py,check.sh} bazel-bin/{frames,unframe}/{candidate,candidate.verdict} \
    bazel-bin/unframe/unframe.theorem
for pkg in frames unframe; do
    cp bazel-bin/$pkg/candidate "$work/$pkg"
    cmp "$work/$pkg" bazel-bin/$pkg/candidate.verdict
    echo "PASS $pkg executable matches the checked verdict"
done
cp unframe/test.py "$work/"
cd "$work"
python3 -u test.py
