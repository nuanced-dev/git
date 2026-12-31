#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp loosepath/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" loosepath/src/lib.rt' EXIT
    sed -i 's/\*sep != 47 || //' loosepath/src/lib.rt
    if cmp -s loosepath/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //loosepath:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //loosepath:loosepath failed' "$work/result"
    grep -Fq 'specs.canonical' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects ignoring the slash"
    exit
fi
bash /tmp/build.sh //loosepath:candidate
sha256sum build/rattle /git/git loosepath/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt,main.rs,test.py,check.sh} \
    bazel-bin/loosepath/{candidate,candidate.verdict,loosepath.theorem}
cp bazel-bin/loosepath/candidate loosepath/test.py "$work/"
cmp "$work/candidate" bazel-bin/loosepath/candidate.verdict
echo "PASS path executable matches the Rattle verdict"
cd "$work"
python3 -u test.py
