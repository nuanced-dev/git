#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp pairbuild/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" pairbuild/src/lib.rt' EXIT
    sed -i 's/rebuild::check(sources,copied)/true/' pairbuild/src/lib.rt
    if cmp -s pairbuild/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //pairbuild:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //pairbuild:pairbuild failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    echo "PASS proof rejects ignoring the second build directory"
    exit
fi
packages=(addfile loosewrite looseread indexupdate indexinstall indexsnapshot indexwrite
    treegroup treewrite nestedtree commitwrite makecommit showfile commitlink treelink selfsnapshot
    directref refupdate headref headfile advance initrepo listtree treefiles stagepath stagebatch checkedbatch blobguard readtree readancestor checkoutfile checkoutall chaindiff reviewbuild branchtip identitybuild treebuild treeindexwrite branchinstall ancestorinstall ancestorbuild buildinputs treeindex commitinstall pairbuild)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexencode,indexsequence,indexpaths,indexwrite,indexfile,indexinstall,indexsnapshot,indexupdate,frames,unframe,loosepath,looseread,loosewrite,addfile,treegroup,trees,treewrite,nestedtree,commits,commitwrite,makecommit,commitlink,treelink,selfsnapshot,directref,refupdate,headref,headfile,advance,initrepo,listtree,treefiles,indexremove,stagepath,stagebatch,oidcodec,indexlookup,batchcheck,checkedbatch,blobguard,rebuild,selfstage,readtree,readhead,checkoutfile,checkoutall,stagebuild,headbuild,ancestor,readancestor,reviewbuild,treesnapshot,subtreecheck,treedirs,dircheck,rootcheck,twolevel,stagediff,revisiondiff,treediff,diffcheck,leveldiff,commitdiff,chaincheck,historydiff,chaindiff,manifestdiff,byteedit,manifestguard,treesources,commitsources,commitreview,commitedit,parentedit,parentbuild,baselinebuild,branchtip,branchbuild,pinnedbuild,commitmessage,messagebuild,commitidentity,identitybuild,indexabletree,treebuild,treeindex,treeindexwrite,treeinstall,sourceinstall,commitinstall,branchinstall,indexreceipt,exportreceipt,ancestorinstall,ancestorreceipt,ancestorbuild,buildinputs,tipbuild,installbuild,exportbuild,pairbuild}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt}
for p in "${packages[@]}"; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS ${#packages[@]} tested executables match their verdicts"
mkdir "$work/treesources" "$work/commitsources" "$work/commitdiff" "$work/parentedit"
mkdir "$work/treedirs" "$work/twolevel" "$work/indexfile" "$work/indexlookup"
mkdir "$work/indexreceipt" "$work/exportreceipt"
for f in ancestorinstall/files.py ancestorbuild/files.py pairbuild/files.py branchinstall/files.py indexreceipt/files.py exportreceipt/files.py treesources/files.py commitsources/files.py commitdiff/diff.py parentedit/files.py treedirs/dirs.py twolevel/files.py chaindiff/diff.py indexinstall/install.py indexsnapshot/snapshot.py indexwrite/emit.py indexupdate/update.py \
    indexfile/verify.py loosewrite/write.py looseread/read.py addfile/add.py nestedtree/nested.py \
    makecommit/create.py showfile/show.py {commitlink,treelink}/resolve.py selfsnapshot/run.py \
    directref/branch.py branchtip/tip.py refupdate/update.py headref/head.py headfile/cli.py advance/publish.py \
    initrepo/init.py listtree/cli.py treefiles/cli.py stagepath/stage.py blobguard/batch.py indexlookup/lookup.py readtree/import_tree.py readancestor/recover.py checkoutfile/export.py checkoutall/export.py branchinstall/{test.py,check.sh} checkoutall/{test.py,check.sh} pairbuild/{test.py,check.sh}; do
    sha256sum "$f"
    cp "$f" "$work/$f"
done
for p in treewrite commitwrite; do cp loosewrite/write.py "$work/$p/"; done
cp -r checkoutall/{src,proofs,specs,main.rs,BUILD.bazel} "$work/checkoutall/"
cp -r branchinstall/{src,proofs,specs,main.rs,BUILD.bazel} "$work/branchinstall/"
cd "$work/checkoutall"
PYTHONPATH="$work" python3 -u ../pairbuild/test.py
