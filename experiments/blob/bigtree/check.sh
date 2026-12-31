#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp bigtree/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" bigtree/src/lib.rt' EXIT
    sed -i 's/xs.len() > 256/xs.len() > 128/' bigtree/src/lib.rt
    if cmp -s bigtree/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //bigtree:candidate //indexheader:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //bigtree:bigtree failed' "$work/result"
    grep -Fq 'specs.allowed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects reinstating the 128 entry limit"
    exit
fi
packages=(treewrite biginsert bigadd largeadd largewrite bigcached bigstage bigtree bigindex indexheader recursivetree ancestorpath looseread)
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //treewrite:candidate //biginsert:candidate //bigadd:candidate //largeadd:candidate //largewrite:candidate //bigcached:candidate //bigstage:candidate //bigindex:candidate //bigtree:candidate //indexheader:candidate //recursivetree:candidate //ancestorpath:candidate //looseread:candidate
fi
helpers=(biginsert/cli.py bigadd/cli.py bigadd/src/lib.rt largewrite/cli.py loosewrite/write.py bigcached/cli.py bigstage/cli.py recursivediff/cli.py bigindex/cli.py recursivetree/cli.py bigtree/{cli.py,test.py,check.sh} ancestorpath/cli.py branchtip/tip.py directref/branch.py largeblob/cli.py treepath/cli.py looseread/read.py)
sha256sum build/rattle /git/git {treewrite,biginsert,bigadd,bigreplace,largewrite,largeadd,addfile,bigcached,recursivediff,diffcheck,treediff,revisiondiff,stagediff,bigstage,bigtree,bigindex,indexpaths,indexsequence,indexencode,indexentry,indexheader,indexrecords,blob,frames,unframe,loosepath,looseread,trees,oidcodec,listtree,recursivetree,ancestorpath,chaincheck,ancestor,rebuild,showfile,branchtip,directref,headref,readhead,commitlink,commits}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
mkdir "$work/treewrite" "$work/indexheader" "$work/largeadd"
cp --parents "${helpers[@]}" "$work/"
cp loosewrite/write.py "$work/treewrite/"
for p in "${packages[@]}"; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS thirteen executables match their verdicts"
cd "$work/bigtree"
python3 -Bu test.py
