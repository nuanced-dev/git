#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp flatdiff/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" flatdiff/src/lib.rt' EXIT
    sed -i '/if !flatsnapshot::verify(after/d' flatdiff/src/lib.rt
    if cmp -s flatdiff/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //flatdiff:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //flatdiff:flatdiff failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    echo "PASS proof rejects skipping the second tree"
    exit
fi
bash /tmp/build.sh //flatdiff:candidate //diffcheck:candidate
sha256sum build/rattle /git/git {blob,showfile,loosepath,oidcodec,trees,rebuild,stagediff,revisiondiff,indexentry,indexheader,indexrecords,treediff,diffcheck,flatsnapshot,flatdiff}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} flatdiff/{test.py,check.sh}
for p in flatdiff diffcheck; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS both tested executables match their verdicts"
cp flatdiff/test.py "$work/flatdiff/"
cd "$work/flatdiff"
python3 -u test.py
