#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp branchinstall/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" branchinstall/src/lib.rt' EXIT
    sed -i 's/branchtip::check(head,line,branch,id)/true/' branchinstall/src/lib.rt
    if cmp -s branchinstall/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //branchinstall:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //branchinstall:branchinstall failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    echo "PASS proof rejects skipping the branch check"
    exit
fi
bash /tmp/build.sh //branchinstall:candidate //treeindexwrite:candidate //treeindex:candidate //commitinstall:candidate
sha256sum build/rattle /git/git {blob,loosepath,oidcodec,trees,treesnapshot,frames,unframe,looseread,subtreecheck,rebuild,showfile,treedirs,dircheck,rootcheck,twolevel,indexabletree,indexpaths,addfile,indexsequence,indexencode,indexrecords,indexheader,indexentry,indexwrite,treeindex,treeindexwrite,indexinstall,indexfile,treeinstall,blobguard,manifestguard,sourceinstall,commits,commitlink,readhead,commitinstall,branchtip,headref,directref,branchinstall}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} looseread/read.py treedirs/dirs.py branchtip/tip.py directref/branch.py branchinstall/{test.py,files.py,check.sh}
for p in treeindex treeindexwrite commitinstall branchinstall; do
mkdir "$work/$p"
sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
cp bazel-bin/"$p"/candidate "$work/$p/"
cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS four tested executables match their verdicts"
mkdir "$work/looseread" "$work/treedirs"
cp treedirs/dirs.py "$work/treedirs/"
cp looseread/read.py "$work/looseread/"
mkdir "$work/branchtip" "$work/directref"
cp branchtip/tip.py "$work/branchtip/"
cp directref/branch.py "$work/directref/"
cp branchinstall/{test.py,files.py} "$work/branchinstall/"
cd "$work/branchinstall"
PYTHONPATH="$work" python3 -u test.py
