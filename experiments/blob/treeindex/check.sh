#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp treeindex/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" treeindex/src/lib.rt' EXIT
    sed -i 's/same(\&hex,j)/true/' treeindex/src/lib.rt
    if cmp -s treeindex/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //treeindex:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //treeindex:treeindex failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.aligned' "$work/result"
    echo "PASS proof rejects ignoring the staged ID"
    exit
fi
bash /tmp/build.sh //treeindex:candidate //indexabletree:candidate
sha256sum build/rattle /git/git {blob,loosepath,oidcodec,trees,treesnapshot,frames,unframe,looseread,subtreecheck,rebuild,showfile,treedirs,dircheck,rootcheck,twolevel,indexabletree,indexpaths,addfile,indexsequence,indexencode,indexrecords,indexheader,indexentry,treeindex}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} looseread/read.py treedirs/dirs.py treeindex/{test.py,files.py,check.sh}
for p in indexabletree treeindex; do
mkdir "$work/$p"
sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
cp bazel-bin/"$p"/candidate "$work/$p/"
cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS both tested executables match their verdicts"
mkdir "$work/looseread" "$work/treedirs"
cp treedirs/dirs.py "$work/treedirs/"
cp looseread/read.py "$work/looseread/"
cp treeindex/{test.py,files.py} "$work/treeindex/"
cd "$work/treeindex"
PYTHONPATH="$work" python3 -u test.py
