#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp lockedfull/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" lockedfull/src/lib.rt' EXIT
    sed -i 's/if !lockedadd::check/if false \&\& !lockedadd::check/' lockedfull/src/lib.rt
    if cmp -s lockedfull/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //lockedfull:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //lockedfull:lockedfull failed' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects ignoring locked registration"
    exit
fi
packages=(lockedadd worktreeunlock worktreelist worktreelock linkednew linkedattach newbranch linkedall lockedfull wideblob linkedread largeblob linkedadd bigindex indexheader linkedpast linkedancestor linkedhistory linkedhead recursivetree looseread linkedstage bigstage)
if [[ ${1:-} != tested ]]; then
    targets=()
    for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
    bash /tmp/build.sh "${targets[@]}"
fi
helpers=(lockedadd/cli.py worktreeunlock/cli.py worktreelock/cli.py linkednew/cli.py linkedattach/cli.py newbranch/cli.py linkedall/cli.py wideblob/cli.py linkedread/cli.py linkedcached/cli.py lockedfull/{cli.py,test.py,check.sh} linkedpast/{cli.py,test.py,check.sh} linkedhead/cli.py linkedancestor/cli.py largewrite/cli.py loosewrite/write.py bigcached/cli.py bigstage/cli.py recursivediff/cli.py bigindex/cli.py recursivetree/cli.py bigadd/cli.py pastrestore/cli.py bigreplace/cli.py rootrestore/cli.py statrestore/cli.py statadd/cli.py linkedstage/cli.py linkedadd/{cli.py,test.py,check.sh} ancestorpath/cli.py branchtip/tip.py directref/branch.py largeblob/cli.py treepath/cli.py looseread/read.py)
sha256sum build/rattle /git/git {lockedadd,worktreeunlock,worktreelist,worktreelock,lockedfull,linkednew,linkedattach,newbranch,linkedall,wideblob,linkedread,linkedshow,largeblob,linkedcached,linkedpast,linkedrestore,linkedancestor,linkedhistory,linkedpath,linkedtree,linkedhead,statfile,linkedadd,linkedstage,linkedbranch,currentbranch,bigadd,bigreplace,largewrite,largeadd,addfile,bigcached,recursivediff,diffcheck,treediff,revisiondiff,stagediff,bigstage,multiadd,mixedadd,multirestore,mixedrestore,dirstatus,trackedupdate,restoredeleted,restoreall,dirrestore,pastrestore,rootrestore,statrestore,statadd,bigindex,indexpaths,indexsequence,indexencode,indexentry,indexheader,indexrecords,blob,frames,unframe,loosepath,looseread,trees,oidcodec,listtree,recursivetree,ancestorpath,chaincheck,ancestor,rebuild,showfile,branchtip,directref,headref,readhead,commitlink,commits}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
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
echo "PASS 23 executables match their verdicts"
cd "$work/lockedfull"
python3 -Bu test.py
