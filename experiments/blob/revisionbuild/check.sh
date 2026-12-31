#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp revisionbuild/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" revisionbuild/src/lib.rt' EXIT
    sed -i 's/tag == 2/true/' revisionbuild/src/lib.rt
    if cmp -s revisionbuild/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //revisionbuild:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //revisionbuild:revisionbuild failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    echo "PASS proof rejects ignoring the protocol byte"
    exit
fi
packages=(addfile loosewrite looseread indexupdate indexinstall indexsnapshot indexwrite
    treegroup treewrite nestedtree commitwrite makecommit showfile commitlink treelink selfsnapshot
    directref refupdate headref headfile advance initrepo listtree treefiles stagepath stagebatch checkedbatch blobguard readtree readancestor checkoutfile checkoutall revisionbuild)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexencode,indexsequence,indexpaths,indexwrite,indexfile,indexinstall,indexsnapshot,indexupdate,frames,unframe,loosepath,looseread,loosewrite,addfile,treegroup,trees,treewrite,nestedtree,commits,commitwrite,makecommit,commitlink,treelink,selfsnapshot,directref,refupdate,headref,headfile,advance,initrepo,listtree,treefiles,indexremove,stagepath,stagebatch,oidcodec,indexlookup,batchcheck,checkedbatch,blobguard,rebuild,selfstage,readtree,readhead,checkoutfile,checkoutall,stagebuild,headbuild,ancestor,readancestor,revisionbuild}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt}
for p in "${packages[@]}"; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS ${#packages[@]} tested executables match their verdicts"
mkdir "$work/indexfile" "$work/indexlookup"
for f in indexinstall/install.py indexsnapshot/snapshot.py indexwrite/emit.py indexupdate/update.py \
    indexfile/verify.py loosewrite/write.py looseread/read.py addfile/add.py nestedtree/nested.py \
    makecommit/create.py showfile/show.py {commitlink,treelink}/resolve.py selfsnapshot/run.py \
    directref/branch.py refupdate/update.py headref/head.py headfile/cli.py advance/publish.py \
    initrepo/init.py listtree/cli.py treefiles/cli.py stagepath/stage.py blobguard/batch.py indexlookup/lookup.py readtree/import_tree.py readancestor/recover.py checkoutfile/export.py checkoutall/export.py revisionbuild/{test.py,check.sh}; do
    sha256sum "$f"
    cp "$f" "$work/$f"
done
for p in treewrite commitwrite; do cp loosewrite/write.py "$work/$p/"; done
cp -r revisionbuild/{src,proofs,specs,main.rs,BUILD.bazel} "$work/revisionbuild/"
cd "$work/revisionbuild"
python3 -u test.py
