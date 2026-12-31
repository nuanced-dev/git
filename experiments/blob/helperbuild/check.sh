#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp helperbuild/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" helperbuild/src/lib.rt' EXIT
    sed -i 's/rebuild::check(sources,replay)/true/' helperbuild/src/lib.rt
    if cmp -s helperbuild/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //helperbuild:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //helperbuild:helperbuild failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    echo "PASS proof rejects ignoring the first replay sources"
    exit
fi
packages=(addfile loosewrite looseread indexupdate indexinstall indexsnapshot indexwrite
    treegroup treewrite nestedtree commitwrite makecommit showfile commitlink treelink selfsnapshot
    directref refupdate headref headfile advance initrepo listtree treefiles stagepath stagebatch checkedbatch blobguard readtree readancestor checkoutfile checkoutall chaindiff reviewbuild branchtip identitybuild treebuild treeindexwrite branchinstall ancestorinstall ancestorbuild buildinputs treeindex commitinstall indexlookup helperbuild)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexencode,indexsequence,indexpaths,indexwrite,indexfile,indexinstall,indexsnapshot,indexupdate,frames,unframe,loosepath,looseread,loosewrite,addfile,treegroup,trees,treewrite,nestedtree,commits,commitwrite,makecommit,commitlink,treelink,selfsnapshot,directref,refupdate,headref,headfile,advance,initrepo,listtree,treefiles,indexremove,stagepath,stagebatch,oidcodec,indexlookup,batchcheck,checkedbatch,blobguard,rebuild,selfstage,readtree,readhead,checkoutfile,checkoutall,stagebuild,headbuild,ancestor,readancestor,reviewbuild,treesnapshot,subtreecheck,treedirs,dircheck,rootcheck,twolevel,stagediff,revisiondiff,treediff,diffcheck,leveldiff,commitdiff,chaincheck,historydiff,chaindiff,manifestdiff,byteedit,manifestguard,treesources,commitsources,commitreview,commitedit,parentedit,parentbuild,baselinebuild,branchtip,branchbuild,pinnedbuild,commitmessage,messagebuild,commitidentity,identitybuild,indexabletree,treebuild,treeindex,treeindexwrite,treeinstall,sourceinstall,commitinstall,branchinstall,indexreceipt,exportreceipt,ancestorinstall,ancestorreceipt,ancestorbuild,buildinputs,tipbuild,installbuild,exportbuild,pairbuild,encoderbuild,helperbuild}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt}
for p in "${packages[@]}"; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS ${#packages[@]} tested executables match their verdicts"
mkdir "$work/treesources" "$work/commitsources" "$work/commitdiff" "$work/parentedit"
mkdir "$work/treedirs" "$work/twolevel" "$work/indexfile"
mkdir "$work/indexreceipt" "$work/exportreceipt"
for f in ancestorinstall/files.py ancestorbuild/files.py helperbuild/files.py branchinstall/files.py indexreceipt/files.py exportreceipt/files.py treesources/files.py commitsources/files.py commitdiff/diff.py parentedit/files.py treedirs/dirs.py twolevel/files.py chaindiff/diff.py indexinstall/install.py indexsnapshot/snapshot.py indexwrite/emit.py indexupdate/update.py \
    indexfile/verify.py loosewrite/write.py looseread/read.py addfile/add.py nestedtree/nested.py \
    makecommit/create.py showfile/show.py {commitlink,treelink}/resolve.py selfsnapshot/run.py \
    directref/branch.py branchtip/tip.py refupdate/update.py headref/head.py headfile/cli.py advance/publish.py \
    initrepo/init.py listtree/cli.py treefiles/cli.py stagepath/stage.py blobguard/batch.py indexlookup/lookup.py readtree/import_tree.py readancestor/recover.py checkoutfile/{export.py,test.py,check.sh} checkoutall/export.py treeindexwrite/{files.py,test.py,check.sh} branchinstall/{test.py,check.sh} checkoutall/{test.py,check.sh} helperbuild/{test.py,check.sh}; do
    sha256sum "$f"
    cp "$f" "$work/$f"
done
for p in treewrite commitwrite; do cp loosewrite/write.py "$work/$p/"; done
cp -r checkoutall/{src,proofs,specs,main.rs,BUILD.bazel} "$work/checkoutall/"
cp -r branchinstall/{src,proofs,specs,main.rs,BUILD.bazel} "$work/branchinstall/"
cp -r treeindexwrite/{src,proofs,specs,main.rs,BUILD.bazel} "$work/treeindexwrite/"
cp -r checkoutfile/{src,proofs,specs,main.rs,BUILD.bazel} "$work/checkoutfile/"
cd "$work/checkoutall"
PYTHONPATH="$work" python3 -u ../helperbuild/test.py
