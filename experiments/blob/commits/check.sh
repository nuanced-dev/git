#!/usr/bin/env bash
# Inside the prepared Rattle source tree, after staging this package.
set -euo pipefail
cd /rt/rattle
run=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp commits/src/lib.rt "$run/original"
    trap 'cp "$run/original" commits/src/lib.rt' EXIT
    sed -i 's/(same(scratch,bs),x)/(false,x)/' commits/src/lib.rt
    if cmp -s "$run/original" commits/src/lib.rt; then exit 1; fi
    if bash /tmp/build.sh //commits:reader >"$run/reject" 2>&1; then exit 1; fi
    cat "$run/reject"
    grep -Fq 'Checking the theorem of //commits:commits failed' "$run/reject"
    grep -Fq 'goal returns' "$run/reject"
    echo 'PASS rejecting all bodies violates the acceptance obligation'
    exit
fi
bash /tmp/build.sh //commits:reader //commits:candidate
sha256sum commits/{BUILD.bazel,main.rs,read.rs,src/lib.rt,specs/*.antt,proofs/*.antt,codec.py,test.py,check.sh} \
    bazel-bin/commits/{commits.theorem,reader,reader.verdict,candidate,candidate.verdict} /git/git
for p in reader candidate; do
    cp bazel-bin/commits/$p "$run/"
    cmp "$run/$p" "bazel-bin/commits/$p.verdict"
    echo "PASS $p test copy matches verdict byte for byte"
done
cp commits/{test.py,codec.py} "$run/"
cd "$run"
python3 -u test.py
python3 -u codec.py
