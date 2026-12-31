#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp restorefrom/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" restorefrom/src/lib.rt' EXIT
    sed -i 's/k == n/k == k/' restorefrom/src/lib.rt
    if cmp -s restorefrom/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //restorefrom:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //restorefrom:restorefrom failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    echo "PASS proof rejects ignoring the requested distance"
    exit
fi
packages=(restorefrom ancestor ancestorfile stagebatch stagepath indexupdate indexinstall indexwrite indexsnapshot looseread listtree commitlink directref headref)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
helpers=(indexfile/verify.py indexsnapshot/snapshot.py indexlookup/lookup.py looseread/read.py
    listtree/cli.py commitlink/resolve.py directref/branch.py headref/head.py stagediff/diff.py checkedbatch/batch.py
    indexinstall/install.py indexwrite/emit.py indexremove/remove.py indexupdate/update.py
    stagepath/stage.py addfile/add.py loosewrite/write.py ancestor/history.py restorefrom/{restore.py,test.py})
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexfile,indexsnapshot,frames,unframe,loosepath,looseread,indexencode,indexsequence,indexpaths,oidcodec,indexlookup,trees,commits,commitlink,listtree,directref,headref,indexupdate,indexremove,stagepath,addfile,stagebatch,batchcheck,indexinstall,indexwrite,unstage,rebuild,ancestor,ancestorfile,restorefrom}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    "${helpers[@]}" restorefrom/check.sh
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    mkdir -p "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS ${#packages[@]} tested executables match their verdicts"
cd "$work/restorefrom"
python3 -u test.py
