#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkedallstatus/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkedallstatus/src/lib.rt' EXIT
    sed -i 's/63,63,32/63,32,32/' linkedallstatus/src/lib.rt
    if cmp -s linkedallstatus/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkedallstatus:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkedallstatus:linkedallstatus failed' "$work/result"
    grep -Fq 'specs.unknown' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fxq "found 1 error" "$work/result"
    echo "PASS proof rejects a missing second question mark"
    exit
fi
packages=(bigadd bigindex bigstage indexheader largeadd largeblob largewrite linkedadd linkedaddedstatus linkeddeletedstatus linkeddirstatus linkedfiles linkedhead linkedinsert linkedunstage linkedothers linkedallstatus linkedstage linkedtree looseread recursivetree rootrestore statadd statfile treepath)
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //bigadd:candidate //bigindex:candidate //bigstage:candidate //indexheader:candidate //largeadd:candidate //largeblob:candidate //largewrite:candidate //linkedadd:candidate //linkedaddedstatus:candidate //linkeddeletedstatus:candidate //linkeddirstatus:candidate //linkedfiles:candidate //linkedhead:candidate //linkedinsert:candidate //linkedunstage:candidate //linkedothers:candidate //linkedallstatus:candidate //linkedstage:candidate //linkedtree:candidate //looseread:candidate //recursivetree:candidate //rootrestore:candidate //statadd:candidate //statfile:candidate //treepath:candidate
fi
helpers=(ancestorpath/cli.py bigadd/cli.py bigcached/cli.py bigindex/cli.py bigreplace/cli.py bigstage/cli.py branchtip/tip.py directref/branch.py largeblob/cli.py largewrite/cli.py linkedadd/cli.py linkedaddedstatus/cli.py linkeddeletedstatus/cli.py linkeddirstatus/cli.py linkedfiles/cli.py linkedhead/cli.py linkedinsert/cli.py linkedunstage/cli.py linkedothers/cli.py linkedallstatus/{cli.py,test.py,check.sh} linkedmultistatus/cli.py linkedstage/cli.py linkedtree/cli.py looseread/read.py loosewrite/write.py pastrestore/cli.py recursivediff/cli.py recursivetree/cli.py rootrestore/cli.py statadd/cli.py statrestore/cli.py treepath/cli.py)
sha256sum build/rattle /git/git {addfile,ancestor,ancestorpath,bigadd,bigcached,bigindex,biginsert,bigremove,bigreplace,bigstage,bigstatus,bigwork,blob,branchtip,chaincheck,commitlink,commits,currentbranch,diffcheck,directref,dirfiles,dirrestore,dirstatus,frames,headref,indexencode,indexentry,indexheader,indexpaths,indexrecords,indexsequence,largeadd,largeblob,largewrite,linkedadd,linkedaddedstatus,linkedbranch,linkeddeletedstatus,linkeddirstatus,linkedfiles,linkedhead,linkedinsert,linkedunstage,linkedothers,linkedallstatus,linkedmultistatus,linkedpath,linkedshow,linkedstage,linkedstatus,linkedtree,listtree,loosepath,looseread,mixedadd,mixedrestore,multiadd,multirestore,oidcodec,pastrestore,pathstatus,readhead,rebuild,recursivediff,recursivetree,restoreall,restoredeleted,revisiondiff,rootrestore,showfile,stagediff,statadd,statfile,statrestore,trackedupdate,treediff,treepath,trees,unframe}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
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
echo "PASS 25 executables match their verdicts"
cd "$work/linkedallstatus"
python3 -Bu test.py
