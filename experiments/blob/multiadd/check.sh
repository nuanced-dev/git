#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp multiadd/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" multiadd/src/lib.rt' EXIT
    sed -i 's/same(b,a)/same(a,a)/' multiadd/src/lib.rt
    if cmp -s multiadd/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //multiadd:candidate //indexheader:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //multiadd:multiadd failed' "$work/result"
    grep -Fq 'specs.merged' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects changing an unrequested entry"
    exit
fi
packages=(largeadd largewrite bigcached bigstage multiadd bigindex indexheader recursivetree ancestorpath looseread)
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //largeadd:candidate //largewrite:candidate //bigcached:candidate //bigstage:candidate //bigindex:candidate //multiadd:candidate //indexheader:candidate //recursivetree:candidate //ancestorpath:candidate //looseread:candidate
fi
helpers=(largewrite/cli.py loosewrite/write.py bigcached/cli.py bigstage/cli.py recursivediff/cli.py bigindex/cli.py recursivetree/cli.py bigadd/cli.py multiadd/{cli.py,test.py,check.sh} ancestorpath/cli.py branchtip/tip.py directref/branch.py largeblob/cli.py treepath/cli.py looseread/read.py)
sha256sum build/rattle /git/git {bigreplace,largewrite,largeadd,addfile,bigcached,recursivediff,diffcheck,treediff,revisiondiff,stagediff,bigstage,multiadd,bigindex,indexpaths,indexsequence,indexencode,indexentry,indexheader,indexrecords,blob,frames,unframe,loosepath,looseread,trees,oidcodec,listtree,recursivetree,ancestorpath,chaincheck,ancestor,rebuild,showfile,branchtip,directref,headref,readhead,commitlink,commits}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
mkdir "$work/indexheader" "$work/largeadd"
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS ten executables match their verdicts"
cd "$work/multiadd"
python3 -Bu test.py
