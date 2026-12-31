#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkedbootstrap/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkedbootstrap/src/lib.rt' EXIT
    sed -i 's/paired(original,rs)/true/' linkedbootstrap/src/lib.rt
    if cmp -s linkedbootstrap/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkedbootstrap:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkedbootstrap:linkedbootstrap failed' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq "found 1 error" "$work/result"
    echo "PASS proof rejects ignoring the original stage rows"
    exit
fi
packages=(linkedrecheckout linkedcycle bigadd bigindex bigstage bigstatus bigtree commitwrite directref indexheader largeadd largeblob largewrite linkedadd linkedadvance linkedancestor linkedcommit linkedbootstrap linkedfiles linkedhead linkedhistory linkedpast linkedpath linkedpopulate linkedread linkedshow linkedstage linkedstatus linkedtree linkedwrite looseread presenttree recursivetree refupdate rootrestore statadd treepath treewrite)
if [[ ${1:-} != tested ]]; then
    targets=()
    for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
    bash /tmp/build.sh "${targets[@]}"
fi
helpers=(ancestorpath/cli.py bigadd/cli.py bigcached/cli.py bigindex/cli.py bigreplace/cli.py bigstage/cli.py bigtree/cli.py branchtip/tip.py directref/branch.py largeblob/cli.py largewrite/cli.py linkedadd/{cli.py,test.py,check.sh} linkedadvance/{cli.py,test.py,check.sh} linkedancestor/cli.py linkedcached/cli.py linkedcommit/{cli.py,test.py,check.sh} linkedbootstrap/{test.py,check.sh} linkedfiles/cli.py linkedhead/cli.py linkedpast/{cli.py,test.py,check.sh} linkedpath/cli.py linkedpopulate/cli.py linkedread/cli.py linkedshow/cli.py linkedstage/cli.py linkedstatus/cli.py linkedtree/cli.py linkedwrite/{cli.py,test.py,check.sh} looseread/read.py loosewrite/write.py pastrestore/cli.py presenttree/cli.py recursivediff/cli.py recursivetree/cli.py refupdate/update.py rootrestore/cli.py statadd/cli.py statrestore/cli.py treepath/cli.py)
sha256sum build/rattle /git/git {linkedrecheckout,linkedrebuild,dirbuild,largeexport,largecheckout,linkedcycle,addfile,advance,ancestor,ancestorpath,bigadd,bigadvance,bigcached,bigindex,bigreplace,bigstage,bigstatus,bigtree,bigwork,blob,branchtip,chaincheck,commitlink,commits,commitwrite,currentbranch,diffcheck,directref,dirfiles,dirrestore,dirstatus,frames,headref,indexencode,indexentry,indexheader,indexpaths,indexrecords,indexsequence,largeadd,largeblob,largewrite,linkedadd,linkedadvance,linkedancestor,linkedbranch,linkedcached,linkedcommit,linkedbootstrap,linkedfiles,linkedhead,linkedhistory,linkedpast,linkedpath,linkedpopulate,linkedread,linkedrestore,linkedshow,linkedstage,linkedstatus,linkedtree,linkedwrite,listtree,loosepath,looseread,makecommit,mixedadd,mixedrestore,multiadd,multirestore,oidcodec,pastrestore,pathstatus,presenttree,readhead,rebuild,recursivediff,recursivetree,refupdate,restoreall,restoredeleted,revisiondiff,rootrestore,selfsnapshot,showfile,stagedbranch,stagedcommit,stagediff,statadd,statfile,statrestore,trackedupdate,treediff,treepath,trees,treewrite,unframe}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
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
echo "PASS 38 executables match their verdicts"
cd "$work/linkedbootstrap"
python3 -Bu test.py
