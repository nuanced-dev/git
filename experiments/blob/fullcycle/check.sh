#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp fullcycle/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" fullcycle/src/lib.rt' EXIT
    sed -i 's/same(line,initial)/true/' fullcycle/src/lib.rt
    if cmp -s fullcycle/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //fullcycle:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //fullcycle:fullcycle failed' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    test "$(grep -c "^error:" "$work/result")" = 1
    echo "PASS proof rejects ignoring the checkout root"
    exit
fi
packages=(bigadd bigindex bigstage bigstatus bigtree commitwrite directref fullcycle indexheader largeadd largeblob largewrite linkedadd linkedadvance linkedall linkedancestor linkedattach linkedcommit linkedcycle linkedfiles linkedfull linkedhead linkedhistory linkednew linkedpast linkedpath linkedpopulate linkedread linkedshow linkedstage linkedstatus linkedtree linkedwrite looseread newbranch presenttree recursivetree refupdate rootrestore statadd treepath treewrite wideblob)
if [[ ${1:-} != tested ]]; then
    targets=()
    for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
    bash /tmp/build.sh "${targets[@]}"
fi
helpers=(ancestorpath/cli.py bigadd/cli.py bigcached/cli.py bigindex/cli.py bigreplace/cli.py bigstage/cli.py bigtree/cli.py branchtip/tip.py directref/branch.py fullcycle/{cli.py,test.py,check.sh} largeblob/cli.py largewrite/cli.py linkedadd/{cli.py,test.py,check.sh} linkedadvance/{cli.py,test.py,check.sh} linkedall/cli.py linkedancestor/cli.py linkedattach/cli.py linkedcached/cli.py linkedcommit/{cli.py,test.py,check.sh} linkedcycle/{test.py,check.sh} linkedfiles/cli.py linkedfull/{cli.py,test.py,check.sh} linkedhead/cli.py linkednew/cli.py linkedpast/{cli.py,test.py,check.sh} linkedpath/cli.py linkedpopulate/cli.py linkedread/cli.py linkedshow/cli.py linkedstage/cli.py linkedstatus/cli.py linkedtree/cli.py linkedwrite/{cli.py,test.py,check.sh} looseread/read.py loosewrite/write.py newbranch/cli.py pastrestore/cli.py presenttree/cli.py recursivediff/cli.py recursivetree/cli.py refupdate/update.py rootrestore/cli.py statadd/cli.py statrestore/cli.py treepath/cli.py wideblob/cli.py)
sha256sum build/rattle /git/git {addfile,advance,ancestor,ancestorpath,bigadd,bigadvance,bigcached,bigindex,bigreplace,bigstage,bigstatus,bigtree,bigwork,blob,branchtip,chaincheck,commitlink,commits,commitwrite,currentbranch,diffcheck,directref,dirfiles,dirrestore,dirstatus,frames,fullcycle,headref,indexencode,indexentry,indexheader,indexpaths,indexrecords,indexsequence,largeadd,largeblob,largewrite,linkedadd,linkedadvance,linkedall,linkedancestor,linkedattach,linkedbranch,linkedcached,linkedcommit,linkedcycle,linkedfiles,linkedfull,linkedhead,linkedhistory,linkednew,linkedpast,linkedpath,linkedpopulate,linkedread,linkedrestore,linkedshow,linkedstage,linkedstatus,linkedtree,linkedwrite,listtree,loosepath,looseread,makecommit,mixedadd,mixedrestore,multiadd,multirestore,newbranch,oidcodec,pastrestore,pathstatus,presenttree,readhead,rebuild,recursivediff,recursivetree,refupdate,restoreall,restoredeleted,revisiondiff,rootrestore,selfsnapshot,showfile,stagedbranch,stagedcommit,stagediff,statadd,statfile,statrestore,trackedupdate,treediff,treepath,trees,treewrite,unframe,wideblob}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
mkdir "$work/indexheader" "$work/largeadd"
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    mkdir -p "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
cp "$work/linkedstage/candidate" "$work/linkedstage/linkedstage"
cp "$work/bigstage/candidate" "$work/linkedstage/bigstage"
cp loosewrite/write.py "$work/treewrite/"
cp loosewrite/write.py "$work/commitwrite/"
echo "PASS 43 executables match their verdicts"
cd "$work/fullcycle"
python3 -Bu test.py
