#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkedrefundo/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkedrefundo/src/lib.rt' EXIT
    sed -i 's/linkedrefremove::check(b,branch,line,q,s,k,count,tree,mid,ys)/true/' linkedrefundo/src/lib.rt
    if cmp -s linkedrefundo/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkedrefundo:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkedrefundo:linkedrefundo failed' "$work/result"
    grep -Fq 'specs.restored' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fxq "found 1 error" "$work/result"
    echo "PASS proof rejects ignoring the removal step"
    exit
fi
packages=(linkedrefpair recursivetree linkedrefcached pastbranch linkedattach linkedancestor linkedreftree linkedrefundo linkedhead linkedtree treepath statfile looseread linkedadd linkedstage bigstage rootrestore largeadd largewrite bigadd statadd bigindex indexheader)
if [[ ${1:-} != tested ]]; then
    targets=()
    for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
    bash /tmp/build.sh "${targets[@]}"
fi
helpers=(linkedrefpair/cli.py linkedrefcached/cli.py linkedcached/cli.py linkedpast/cli.py pastbranch/cli.py linkedattach/cli.py linkedancestor/cli.py linkedreftree/cli.py linkedrefundo/{cli.py,test.py,check.sh} linkedhead/cli.py linkedtree/cli.py largewrite/cli.py loosewrite/write.py bigcached/cli.py bigstage/cli.py recursivediff/cli.py bigindex/cli.py recursivetree/cli.py bigadd/cli.py pastrestore/cli.py bigreplace/cli.py rootrestore/cli.py statrestore/cli.py statadd/cli.py linkedstage/cli.py linkedadd/{cli.py,test.py,check.sh} ancestorpath/cli.py branchtip/tip.py directref/branch.py largeblob/cli.py treepath/cli.py looseread/read.py)
sha256sum build/rattle /git/git {pastbranch,newbranch,linkedattach,linkedancestor,linkedref,linkedreftree,linkedrefshow,linkedrestore,linkedrefrestore,linkedrefinsert,linkedrefundo,linkedrefpair,linkedrefremove,bigremove,biginsert,linkedcached,linkedrefcached,linkedpath,linkedtree,linkedhead,statfile,linkedadd,linkedstage,linkedbranch,currentbranch,bigadd,bigreplace,largewrite,largeadd,addfile,bigcached,recursivediff,diffcheck,treediff,revisiondiff,stagediff,bigstage,multiadd,mixedadd,multirestore,mixedrestore,dirstatus,trackedupdate,restoredeleted,restoreall,dirrestore,pastrestore,rootrestore,statrestore,statadd,bigindex,indexpaths,indexsequence,indexencode,indexentry,indexheader,indexrecords,blob,frames,unframe,loosepath,looseread,trees,oidcodec,listtree,recursivetree,ancestorpath,chaincheck,ancestor,rebuild,showfile,branchtip,directref,headref,readhead,commitlink,commits}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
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
echo "PASS twenty-three executables match their verdicts"
cd "$work/linkedrefundo"
python3 -Bu test.py
