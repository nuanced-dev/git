#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp bigwork/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" bigwork/src/lib.rt' EXIT
    sed -i 's/true,68/true,77/' bigwork/src/lib.rt
    if cmp -s bigwork/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //bigwork:candidate //indexheader:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //bigwork:bigwork failed' "$work/result"
    grep -Fq 'specs.status' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects reporting deletion as modification"
    exit
fi
packages=(bigadd largeblob largeadd largewrite bigcached bigstage bigwork bigindex indexheader recursivetree ancestorpath looseread)
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //bigadd:candidate //largeblob:candidate //largeadd:candidate //largewrite:candidate //bigcached:candidate //bigstage:candidate //bigindex:candidate //bigwork:candidate //indexheader:candidate //recursivetree:candidate //ancestorpath:candidate //looseread:candidate
fi
helpers=(bigadd/cli.py largewrite/cli.py loosewrite/write.py bigcached/cli.py bigstage/cli.py recursivediff/cli.py bigindex/cli.py recursivetree/cli.py bigwork/{cli.py,test.py,check.sh} ancestorpath/cli.py branchtip/tip.py directref/branch.py largeblob/cli.py treepath/cli.py looseread/read.py)
sha256sum build/rattle /git/git {bigadd,largeblob,bigreplace,largewrite,largeadd,addfile,bigcached,recursivediff,diffcheck,treediff,revisiondiff,stagediff,bigstage,bigwork,bigindex,indexpaths,indexsequence,indexencode,indexentry,indexheader,indexrecords,blob,frames,unframe,loosepath,looseread,trees,oidcodec,listtree,recursivetree,ancestorpath,chaincheck,ancestor,rebuild,showfile,branchtip,directref,headref,readhead,commitlink,commits}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
mkdir "$work/indexheader" "$work/largeadd"
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS twelve executables match their verdicts"
cd "$work/bigwork"
python3 -Bu test.py
