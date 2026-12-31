#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp byteedit/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" byteedit/src/lib.rt' EXIT
    sed -i 's/same(tail,rest)/true/' byteedit/src/lib.rt
    if cmp -s byteedit/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //byteedit:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //byteedit:byteedit failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    echo "PASS proof rejects ignoring the suffix"
    exit
fi
bash /tmp/build.sh //byteedit:candidate
sha256sum build/rattle /git/git byteedit/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} byteedit/{check.sh,main.rs,test.py} reviewbuild/{src/lib.rt,specs/Lib.antt}
sha256sum bazel-bin/byteedit/{candidate,candidate.verdict,byteedit.theorem}
cp --parents reviewbuild/{src/lib.rt,specs/Lib.antt} "$work/"
cp bazel-bin/byteedit/candidate byteedit/test.py "$work/"
cmp "$work/candidate" bazel-bin/byteedit/candidate.verdict
echo "PASS executable matches its verdict"
cd "$work"
python3 -u test.py
