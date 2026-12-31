#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp multirestore/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" multirestore/src/lib.rt' EXIT
    sed -i 's/same(p,q)/same(p,p)/' multirestore/src/lib.rt
    if cmp -s multirestore/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //multirestore:candidate //indexheader:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //multirestore:multirestore failed' "$work/result"
    grep -Fq 'specs.paired' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects using a different HEAD path"
    exit
fi
packages=(largeadd largewrite bigcached bigstage multiadd multirestore bigindex indexheader recursivetree ancestorpath looseread)
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //largeadd:candidate //largewrite:candidate //bigcached:candidate //multiadd:candidate //bigstage:candidate //bigindex:candidate //multirestore:candidate //indexheader:candidate //recursivetree:candidate //ancestorpath:candidate //looseread:candidate
fi
helpers=(largewrite/cli.py loosewrite/write.py bigcached/cli.py bigstage/cli.py recursivediff/cli.py bigindex/cli.py recursivetree/cli.py bigadd/cli.py multiadd/cli.py multirestore/{cli.py,test.py,check.sh} ancestorpath/cli.py branchtip/tip.py directref/branch.py largeblob/cli.py treepath/cli.py looseread/read.py)
sha256sum build/rattle /git/git {bigreplace,largewrite,largeadd,addfile,bigcached,recursivediff,diffcheck,treediff,revisiondiff,stagediff,bigstage,multiadd,multirestore,bigindex,indexpaths,indexsequence,indexencode,indexentry,indexheader,indexrecords,blob,frames,unframe,loosepath,looseread,trees,oidcodec,listtree,recursivetree,ancestorpath,chaincheck,ancestor,rebuild,showfile,branchtip,directref,headref,readhead,commitlink,commits}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
mkdir "$work/indexheader" "$work/largeadd"
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS eleven executables match their verdicts"
cd "$work/multirestore"
python3 -Bu test.py
