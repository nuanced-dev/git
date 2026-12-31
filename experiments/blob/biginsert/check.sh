#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp biginsert/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" biginsert/src/lib.rt' EXIT
    sed -i 's/same(b,id)/same(b,b)/' biginsert/src/lib.rt
    if cmp -s biginsert/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //biginsert:candidate //indexheader:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //biginsert:biginsert failed' "$work/result"
    grep -Fq 'specs.inserted' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects ignoring the inserted ID"
    exit
fi
packages=(bigadd largeadd largewrite bigcached bigstage biginsert bigindex indexheader recursivetree ancestorpath looseread)
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //bigadd:candidate //largeadd:candidate //largewrite:candidate //bigcached:candidate //bigstage:candidate //bigindex:candidate //biginsert:candidate //indexheader:candidate //recursivetree:candidate //ancestorpath:candidate //looseread:candidate
fi
helpers=(bigadd/cli.py bigadd/src/lib.rt largewrite/cli.py loosewrite/write.py bigcached/cli.py bigstage/cli.py recursivediff/cli.py bigindex/cli.py recursivetree/cli.py biginsert/{cli.py,test.py,check.sh} ancestorpath/cli.py branchtip/tip.py directref/branch.py largeblob/cli.py treepath/cli.py looseread/read.py)
sha256sum build/rattle /git/git {bigadd,bigreplace,largewrite,largeadd,addfile,bigcached,recursivediff,diffcheck,treediff,revisiondiff,stagediff,bigstage,biginsert,bigindex,indexpaths,indexsequence,indexencode,indexentry,indexheader,indexrecords,blob,frames,unframe,loosepath,looseread,trees,oidcodec,listtree,recursivetree,ancestorpath,chaincheck,ancestor,rebuild,showfile,branchtip,directref,headref,readhead,commitlink,commits}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
mkdir "$work/indexheader" "$work/largeadd"
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS eleven executables match their verdicts"
cd "$work/biginsert"
python3 -Bu test.py
