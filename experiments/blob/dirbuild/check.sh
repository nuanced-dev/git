#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp dirbuild/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" dirbuild/src/lib.rt' EXIT
    sed -i 's/same(b,c)/same(b,b)/' dirbuild/src/lib.rt
    if cmp -s dirbuild/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //dirbuild:candidate //indexheader:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //dirbuild:dirbuild failed' "$work/result"
    grep -Fq 'specs.relative' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects ignoring changed build contents"
    exit
fi
packages=(bigchanges biginsert bigremove bigadd largeblob largeadd largewrite bigcached bigstage dirfiles dircheckout dirbuild bigindex indexheader recursivetree ancestorpath looseread)
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //bigchanges:candidate //biginsert:candidate //bigremove:candidate //bigadd:candidate //largeblob:candidate //largeadd:candidate //largewrite:candidate //bigcached:candidate //dircheckout:candidate //dirfiles:candidate //bigstage:candidate //bigindex:candidate //dirbuild:candidate //indexheader:candidate //recursivetree:candidate //ancestorpath:candidate //looseread:candidate
fi
helpers=(biginsert/src/lib.rt bigremove/src/lib.rt biginsert/cli.py bigremove/cli.py bigadd/src/lib.rt bigwork/cli.py bigadd/cli.py largewrite/cli.py loosewrite/write.py bigcached/cli.py bigstage/cli.py recursivediff/cli.py bigindex/cli.py recursivetree/cli.py dirfiles/cli.py dircheckout/cli.py dirbuild/{test.py,check.sh} ancestorpath/cli.py branchtip/tip.py directref/branch.py largeblob/cli.py treepath/cli.py looseread/read.py)
sha256sum build/rattle /git/git {bigchanges,biginsert,bigremove,bigwork,pathstatus,bigadd,largeblob,bigreplace,largewrite,largeadd,addfile,bigcached,recursivediff,diffcheck,treediff,revisiondiff,stagediff,bigstage,dirstatus,dirfiles,largecheckout,largeexport,dircheckout,dirbuild,bigindex,indexpaths,indexsequence,indexencode,indexentry,indexheader,indexrecords,blob,frames,unframe,loosepath,looseread,trees,oidcodec,listtree,recursivetree,ancestorpath,chaincheck,ancestor,rebuild,showfile,branchtip,directref,headref,readhead,commitlink,commits}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
mkdir "$work/bigchanges" "$work/indexheader" "$work/largeadd"
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS seventeen executables match their verdicts"
cd "$work/dirbuild"
python3 -Bu test.py
