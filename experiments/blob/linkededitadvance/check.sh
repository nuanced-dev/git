#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkededitadvance/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkededitadvance/src/lib.rt' EXIT
    sed -i 's/!same(initial,head)/false/' linkededitadvance/src/lib.rt
    if cmp -s linkededitadvance/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkededitadvance:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkededitadvance:linkededitadvance failed' "$work/result"
    grep -Fq 'specs.ready' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fxq "found 1 error" "$work/result"
    echo "PASS proof rejects ignoring the initial symbolic HEAD"
    exit
fi
packages=(linkededitcommit directref refupdate linkededittree commitwrite linkedpairadd linkedpairtree linkedwrite treewrite bigtree presenttree recursivetree linkedadd linkedpairstatus linkedtree treepath largeblob linkedhead looseread linkededitadvance linkedstage bigstage rootrestore largeadd largewrite bigadd statadd bigindex indexheader)
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //linkededitcommit:candidate //directref:candidate //refupdate:candidate //linkededittree:candidate //commitwrite:candidate //linkedpairadd:candidate //linkedpairtree:candidate //linkedwrite:candidate //treewrite:candidate //bigtree:candidate //presenttree:candidate //recursivetree:candidate //linkedadd:candidate //linkedpairstatus:candidate //linkedtree:candidate //treepath:candidate //largeblob:candidate //linkedhead:candidate //looseread:candidate //linkededitadvance:candidate //linkedstage:candidate //bigstage:candidate //rootrestore:candidate //largeadd:candidate //largewrite:candidate //bigadd:candidate //bigindex:candidate //statadd:candidate //indexheader:candidate
fi
helpers=(linkededitcommit/cli.py refupdate/update.py linkededittree/cli.py linkedpairadd/cli.py linkedpairtree/cli.py linkedwrite/cli.py bigtree/cli.py presenttree/cli.py linkedattach/cli.py linkedstatus/cli.py linkedadd/cli.py linkedpairstatus/cli.py linkedtree/cli.py linkedhead/cli.py largewrite/cli.py loosewrite/write.py bigcached/cli.py bigstage/cli.py recursivediff/cli.py bigindex/cli.py recursivetree/cli.py bigadd/cli.py pastrestore/cli.py bigreplace/cli.py rootrestore/cli.py statrestore/cli.py statadd/cli.py linkedstage/cli.py linkededitadvance/{cli.py,test.py,check.sh} ancestorpath/cli.py branchtip/tip.py directref/branch.py largeblob/cli.py treepath/cli.py looseread/read.py)
sha256sum build/rattle /git/git {linkededitcommit,linkedpairadvance,linkedadvance,bigadvance,stagedbranch,advance,refupdate,selfsnapshot,linkededittree,linkedpaircommit,linkedcommit,commitwrite,stagedcommit,makecommit,linkedpairadd,linkedpairtree,linkedwrite,treewrite,bigtree,presenttree,recursivetree,linkedadd,linkedpairstatus,linkedstatus,linkedpath,linkedshow,linkedhead,linkedtree,treepath,largeblob,bigstatus,pathstatus,bigwork,linkededitadvance,linkedstage,linkedbranch,currentbranch,bigadd,bigreplace,largewrite,largeadd,addfile,bigcached,recursivediff,diffcheck,treediff,revisiondiff,stagediff,bigstage,multiadd,mixedadd,multirestore,mixedrestore,dirstatus,trackedupdate,restoredeleted,restoreall,dirrestore,pastrestore,rootrestore,statrestore,statadd,bigindex,indexpaths,indexsequence,indexencode,indexentry,indexheader,indexrecords,blob,frames,unframe,loosepath,looseread,trees,oidcodec,listtree,recursivetree,ancestorpath,chaincheck,ancestor,rebuild,showfile,branchtip,directref,headref,readhead,commitlink,commits}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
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
echo "PASS twenty-nine executables match their verdicts"
cd "$work/linkededitadvance"
python3 -Bu test.py
