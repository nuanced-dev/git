#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp readancestor/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" readancestor/src/lib.rt' EXIT
    sed -i 's/!same(\&chosen,\&line)/false/' readancestor/src/lib.rt
    if cmp -s readancestor/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //readancestor:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //readancestor:readancestor failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.' "$work/result"
    echo "PASS proof rejects ignoring the selected ancestor ID"
    exit
fi
packages=(listtree treefiles looseread indexinstall indexwrite readtree directref headref commitlink readancestor)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexencode,indexsequence,indexpaths,indexwrite,indexfile,indexinstall,frames,unframe,loosepath,looseread,trees,oidcodec,listtree,treefiles,addfile,readtree,commits,commitlink,directref,headref,rebuild,ancestor,readhead,readancestor}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt}
for p in "${packages[@]}"; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS ${#packages[@]} tested executables match their verdicts"
for f in indexinstall/install.py indexwrite/emit.py looseread/read.py listtree/cli.py treefiles/cli.py readtree/import_tree.py directref/branch.py headref/head.py readancestor/{recover.py,test.py,check.sh}; do
    sha256sum "$f"
    cp "$f" "$work/$f"
done
cd "$work/readancestor"
python3 -u test.py
