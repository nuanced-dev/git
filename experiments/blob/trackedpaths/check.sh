#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp trackedpaths/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" trackedpaths/src/lib.rt' EXIT
    sed -i "s/k-1,xt,yt,rest/k-1,xt,ys,rest/" trackedpaths/src/lib.rt
    if cmp -s trackedpaths/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //trackedpaths:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //trackedpaths:trackedpaths failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.merge' "$work/result"
    echo "PASS proof rejects consuming only one equal head"
    exit
fi
packages=(trackedpaths listfiles treefiles listtree looseread)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
helpers=(indexfile/verify.py listfiles/cli.py treefiles/cli.py looseread/read.py listtree/cli.py trackedpaths/{paths.py,test.py})
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexfile,listfiles,indexencode,indexsequence,indexpaths,frames,unframe,loosepath,looseread,trees,oidcodec,listtree,treefiles,trackedpaths}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    "${helpers[@]}" trackedpaths/check.sh
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS five tested executables match their verdicts"
cd "$work/trackedpaths"
python3 -u test.py
