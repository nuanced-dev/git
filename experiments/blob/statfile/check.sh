#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp statfile/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" statfile/src/lib.rt' EXIT
    sed -i 's/same(out,old)/true/' statfile/src/lib.rt
    if cmp -s statfile/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //statfile:candidate //indexheader:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //statfile:statfile failed' "$work/result"
    grep -Fq 'specs.exact' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects changing unselected records"
    exit
fi
packages=(bigcached bigstage pastrestore rootrestore restoreall statfile bigindex indexheader recursivetree ancestorpath looseread)
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //bigcached:candidate //bigstage:candidate //pastrestore:candidate //rootrestore:candidate //restoreall:candidate //bigindex:candidate //statfile:candidate //indexheader:candidate //recursivetree:candidate //ancestorpath:candidate //looseread:candidate
fi
helpers=(largewrite/cli.py loosewrite/write.py bigcached/cli.py bigstage/cli.py recursivediff/cli.py bigindex/cli.py recursivetree/cli.py bigadd/cli.py pastrestore/cli.py restoreall/cli.py rootrestore/cli.py statrestore/cli.py statfile/{cli.py,test.py,check.sh} ancestorpath/cli.py branchtip/tip.py directref/branch.py largeblob/cli.py treepath/cli.py looseread/read.py)
sha256sum build/rattle /git/git {bigreplace,largewrite,largeadd,addfile,bigcached,recursivediff,diffcheck,treediff,revisiondiff,stagediff,bigstage,multiadd,mixedadd,multirestore,mixedrestore,dirstatus,trackedupdate,restoredeleted,restoreall,dirrestore,pastrestore,rootrestore,statrestore,statfile,bigindex,indexpaths,indexsequence,indexencode,indexentry,indexheader,indexrecords,blob,frames,unframe,loosepath,looseread,trees,oidcodec,listtree,recursivetree,ancestorpath,chaincheck,ancestor,rebuild,showfile,branchtip,directref,headref,readhead,commitlink,commits}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
mkdir "$work/indexheader" "$work/largeadd"
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    mkdir -p "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS eleven executables match their verdicts"
cd "$work/statfile"
python3 -Bu test.py
