#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp bigadvance/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" bigadvance/src/lib.rt' EXIT
    sed -i 's/!same(intended,body)/false/' bigadvance/src/lib.rt
    if cmp -s bigadvance/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //bigadvance:candidate //indexheader:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //bigadvance:bigadvance failed' "$work/result"
    grep -Fq 'specs.ready' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects skipping stored body equality"
    exit
fi
packages=(bigcommit refupdate directref presenttree commitwrite branchtip bigtree treewrite biginsert bigadd largeadd largewrite bigcached bigstage bigadvance bigindex indexheader recursivetree ancestorpath looseread)
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //bigcommit:candidate //refupdate:candidate //directref:candidate //presenttree:candidate //commitwrite:candidate //branchtip:candidate //bigtree:candidate //treewrite:candidate //biginsert:candidate //bigadd:candidate //largeadd:candidate //largewrite:candidate //bigcached:candidate //bigstage:candidate //bigindex:candidate //bigadvance:candidate //indexheader:candidate //recursivetree:candidate //ancestorpath:candidate //looseread:candidate
fi
helpers=(refupdate/update.py presenttree/cli.py bigtree/cli.py biginsert/cli.py bigadd/cli.py bigadd/src/lib.rt largewrite/cli.py loosewrite/write.py bigcached/cli.py bigstage/cli.py recursivediff/cli.py bigindex/cli.py recursivetree/cli.py bigadvance/{cli.py,test.py,check.sh} ancestorpath/cli.py branchtip/tip.py directref/branch.py largeblob/cli.py treepath/cli.py looseread/read.py)
sha256sum build/rattle /git/git {bigcommit,refupdate,selfsnapshot,advance,stagedbranch,presenttree,commitwrite,stagedcommit,makecommit,bigtree,treewrite,biginsert,bigadd,bigreplace,largewrite,largeadd,addfile,bigcached,recursivediff,diffcheck,treediff,revisiondiff,stagediff,bigstage,bigadvance,bigindex,indexpaths,indexsequence,indexencode,indexentry,indexheader,indexrecords,blob,frames,unframe,loosepath,looseread,trees,oidcodec,listtree,recursivetree,ancestorpath,chaincheck,ancestor,rebuild,showfile,branchtip,directref,headref,readhead,commitlink,commits}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
mkdir "$work/bigcommit" "$work/commitwrite" "$work/treewrite" "$work/indexheader" "$work/largeadd"
cp --parents "${helpers[@]}" "$work/"
cp loosewrite/write.py "$work/treewrite/"
cp loosewrite/write.py "$work/commitwrite/"
for p in "${packages[@]}"; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS twenty executables match their verdicts"
cd "$work/bigadvance"
python3 -Bu test.py
