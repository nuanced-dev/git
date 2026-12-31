#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp treeindexwrite/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" treeindexwrite/src/lib.rt' EXIT
    sed -i 's/if !treeindex::verify/if false \&\& !treeindex::verify/' treeindexwrite/src/lib.rt
    if cmp -s treeindexwrite/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //treeindexwrite:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //treeindexwrite:treeindexwrite failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    echo "PASS proof rejects skipping tree validation"
    exit
fi
bash /tmp/build.sh //treeindexwrite:candidate //treeindex:candidate
sha256sum build/rattle /git/git {blob,loosepath,oidcodec,trees,treesnapshot,frames,unframe,looseread,subtreecheck,rebuild,showfile,treedirs,dircheck,rootcheck,twolevel,indexabletree,indexpaths,addfile,indexsequence,indexencode,indexrecords,indexheader,indexentry,indexwrite,treeindex,treeindexwrite}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} looseread/read.py treedirs/dirs.py treeindexwrite/{test.py,files.py,check.sh}
for p in treeindex treeindexwrite; do
mkdir "$work/$p"
sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
cp bazel-bin/"$p"/candidate "$work/$p/"
cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS both tested executables match their verdicts"
mkdir "$work/looseread" "$work/treedirs"
cp treedirs/dirs.py "$work/treedirs/"
cp looseread/read.py "$work/looseread/"
cp treeindexwrite/{test.py,files.py} "$work/treeindexwrite/"
cd "$work/treeindexwrite"
PYTHONPATH="$work" python3 -u test.py
