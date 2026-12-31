#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp ancestorinstall/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" ancestorinstall/src/lib.rt' EXIT
    sed -i 's/!same(\&chosen,\&line)/false/' ancestorinstall/src/lib.rt
    if cmp -s ancestorinstall/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //ancestorinstall:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //ancestorinstall:ancestorinstall failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    echo "PASS proof rejects ignoring the selected ancestor"
    exit
fi
bash /tmp/build.sh //ancestorinstall:candidate //treeindexwrite:candidate //treeindex:candidate //sourceinstall:candidate
sha256sum build/rattle /git/git {blob,loosepath,oidcodec,trees,treesnapshot,frames,unframe,looseread,subtreecheck,rebuild,showfile,treedirs,dircheck,rootcheck,twolevel,indexabletree,indexpaths,addfile,indexsequence,indexencode,indexrecords,indexheader,indexentry,indexwrite,treeindex,treeindexwrite,indexinstall,indexfile,treeinstall,blobguard,manifestguard,sourceinstall,commits,commitlink,readhead,commitinstall,directref,ancestor,chaincheck,ancestorinstall}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} looseread/read.py treedirs/dirs.py sourceinstall/files.py ancestorinstall/{test.py,files.py,check.sh}
for p in treeindex treeindexwrite sourceinstall ancestorinstall; do
mkdir "$work/$p"
sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
cp bazel-bin/"$p"/candidate "$work/$p/"
cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS four tested executables match their verdicts"
mkdir "$work/looseread" "$work/treedirs"
cp treedirs/dirs.py "$work/treedirs/"
cp looseread/read.py "$work/looseread/"
cp sourceinstall/files.py "$work/sourceinstall/"
cp ancestorinstall/{test.py,files.py} "$work/ancestorinstall/"
cd "$work/ancestorinstall"
PYTHONPATH="$work" python3 -u test.py
