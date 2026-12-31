#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp bigcached/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" bigcached/src/lib.rt' EXIT
    sed -i 's/same(oid,h)/same(oid,oid)/' bigcached/src/lib.rt
    if cmp -s bigcached/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //bigcached:candidate //indexheader:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //bigcached:bigcached failed' "$work/result"
    grep -Fq 'specs.staged' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects ignoring the staged object ID"
    exit
fi
packages=(bigstage bigcached bigindex indexheader recursivetree ancestorpath looseread)
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //bigstage:candidate //bigindex:candidate //bigcached:candidate //indexheader:candidate //recursivetree:candidate //ancestorpath:candidate //looseread:candidate
fi
helpers=(bigstage/cli.py recursivediff/cli.py bigindex/cli.py recursivetree/cli.py bigcached/{cli.py,test.py,check.sh} ancestorpath/cli.py branchtip/tip.py directref/branch.py largeblob/cli.py treepath/cli.py looseread/read.py)
sha256sum build/rattle /git/git {recursivediff,diffcheck,treediff,revisiondiff,stagediff,bigstage,bigcached,bigindex,indexpaths,indexsequence,indexencode,indexentry,indexheader,indexrecords,blob,frames,unframe,loosepath,looseread,trees,oidcodec,listtree,recursivetree,ancestorpath,chaincheck,ancestor,rebuild,showfile,branchtip,directref,headref,readhead,commitlink,commits}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
mkdir "$work/indexheader"
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS seven executables match their verdicts"
cd "$work/bigcached"
python3 -Bu test.py
