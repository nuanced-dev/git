#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkededitcheckout/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkededitcheckout/src/lib.rt' EXIT
    sed -i 's/same(branch,head)/true/' linkededitcheckout/src/lib.rt
    if cmp -s linkededitcheckout/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkededitcheckout:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkededitcheckout:linkededitcheckout failed' "$work/result"
    grep -Fq 'specs.pair' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fxq "found 1 error" "$work/result"
    echo "PASS proof rejects ignoring detached HEAD"
    exit
fi
packages=(linkededitcommit directref refupdate linkededittree commitwrite linkedpairadd linkedpairtree linkedwrite treewrite bigtree presenttree recursivetree linkedadd linkedpairstatus linkedtree treepath largeblob linkedhead looseread linkededitadvance linkedstage bigstage rootrestore largeadd largewrite bigadd statadd bigindex indexheader linkededitcheckout linkedfiles linkedpopulate linkedrefread linkedcreate linkedreftree)
if [[ ${1:-} != tested ]]; then
    targets=()
    for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
    bash /tmp/build.sh "${targets[@]}"
fi
helpers=(linkededitcommit/cli.py refupdate/update.py linkededittree/cli.py linkedpairadd/cli.py linkedpairtree/cli.py linkedwrite/cli.py bigtree/cli.py presenttree/cli.py linkedattach/cli.py linkedstatus/cli.py linkedadd/cli.py linkedpairstatus/cli.py linkedtree/cli.py linkedhead/cli.py largewrite/cli.py loosewrite/write.py bigcached/cli.py bigstage/cli.py recursivediff/cli.py bigindex/cli.py recursivetree/cli.py bigadd/cli.py pastrestore/cli.py bigreplace/cli.py rootrestore/cli.py statrestore/cli.py statadd/cli.py linkedstage/cli.py linkededitadvance/cli.py ancestorpath/cli.py branchtip/tip.py directref/branch.py largeblob/cli.py treepath/cli.py looseread/read.py linkededitcheckout/{test.py,check.sh} linkedfiles/cli.py linkedpopulate/cli.py linkedrefread/cli.py linkedcreate/cli.py linkedcached/cli.py linkedrefcached/cli.py linkedreftree/cli.py linkedpast/cli.py linkedancestor/cli.py)
sha256sum build/rattle /git/git {linkededitcommit,linkedpairadvance,linkedadvance,bigadvance,stagedbranch,advance,refupdate,selfsnapshot,linkededittree,linkedpaircommit,linkedcommit,commitwrite,stagedcommit,makecommit,linkedpairadd,linkedpairtree,linkedwrite,treewrite,bigtree,presenttree,recursivetree,linkedadd,linkedpairstatus,linkedstatus,linkedpath,linkedshow,linkedhead,linkedtree,treepath,largeblob,bigstatus,pathstatus,bigwork,linkededitadvance,linkedstage,linkedbranch,currentbranch,bigadd,bigreplace,largewrite,largeadd,addfile,bigcached,recursivediff,diffcheck,treediff,revisiondiff,stagediff,bigstage,multiadd,mixedadd,multirestore,mixedrestore,dirstatus,trackedupdate,restoredeleted,restoreall,dirrestore,pastrestore,rootrestore,statrestore,statadd,bigindex,indexpaths,indexsequence,indexencode,indexentry,indexheader,indexrecords,blob,frames,unframe,loosepath,looseread,trees,oidcodec,listtree,ancestorpath,chaincheck,ancestor,rebuild,showfile,branchtip,directref,headref,readhead,commitlink,commits,linkededitcheckout,dirfiles,linkedread,linkedrecheckout,linkedfiles,linkedpopulate,linkedrefread,linkedcreate,pastbranch,newbranch,linkedattach,linkedancestor,linkedref,linkedreftree,linkedrefshow,linkedrestore,linkedrefrestore,linkedrefinsert,linkedrefpair,biginsert,linkedcached,linkedrefcached,statfile}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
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
echo "PASS thirty-five executables match their verdicts"
cd "$work/linkededitcheckout"
python3 -Bu test.py
