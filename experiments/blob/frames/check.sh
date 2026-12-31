#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp frames/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" frames/src/lib.rt' EXIT
    sed -i 's/b"tree"/b"blob"/' frames/src/lib.rt
    if cmp -s frames/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //frames:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //frames:frames failed' "$work/result"
    grep -Fq 'specs.label' "$work/result"
    echo "PASS proof rejects replacing tree with blob"
    exit
fi
bash /tmp/build.sh //frames:candidate
sha256sum build/rattle /git/git blob/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    frames/{BUILD.bazel,src/lib.rt,main.rs,proofs/*.antt,specs/*.antt,check.sh,test.py} \
    bazel-bin/frames/{frames.theorem,candidate,candidate.verdict}
cp bazel-bin/frames/candidate frames/test.py "$work/"
cmp "$work/candidate" bazel-bin/frames/candidate.verdict
echo "PASS executable matches the Rattle verdict byte for byte"
cd "$work"
python3 -u test.py
