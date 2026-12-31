#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp exportreceipt/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" exportreceipt/src/lib.rt' EXIT
    sed -i 's/stagebuild::check(sources,output)/true/' exportreceipt/src/lib.rt
    if cmp -s exportreceipt/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //exportreceipt:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //exportreceipt:exportreceipt failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    echo "PASS proof rejects ignoring exported file changes"
    exit
fi
bash /tmp/build.sh //exportreceipt:candidate //treeindexwrite:candidate //branchinstall:candidate //checkoutall:candidate //checkoutfile:candidate //looseread:candidate //indexsnapshot:candidate
sha256sum build/rattle /git/git {blob,loosepath,oidcodec,trees,treesnapshot,frames,unframe,looseread,subtreecheck,rebuild,showfile,treedirs,dircheck,rootcheck,twolevel,indexabletree,indexpaths,addfile,indexsequence,indexencode,indexrecords,indexheader,indexentry,indexwrite,treeindex,treeindexwrite,indexinstall,indexfile,treeinstall,blobguard,manifestguard,sourceinstall,commits,commitlink,readhead,commitinstall,branchtip,headref,directref,branchinstall,indexreceipt,checkoutfile,stagebuild,checkoutall,indexsnapshot,indexlookup,exportreceipt}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} looseread/read.py treedirs/dirs.py branchtip/tip.py directref/branch.py branchinstall/files.py indexreceipt/files.py indexfile/verify.py indexlookup/lookup.py indexsnapshot/snapshot.py checkoutfile/export.py checkoutall/export.py exportreceipt/{test.py,files.py,check.sh}
for p in treeindexwrite branchinstall checkoutall checkoutfile looseread indexsnapshot exportreceipt; do
mkdir "$work/$p"
sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
cp bazel-bin/"$p"/candidate "$work/$p/"
cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS seven tested executables match their verdicts"
mkdir "$work/indexreceipt" "$work/indexfile" "$work/indexlookup" "$work/treedirs"
cp --parents indexreceipt/files.py indexfile/verify.py indexlookup/lookup.py indexsnapshot/snapshot.py checkoutfile/export.py checkoutall/export.py "$work/"
cp treedirs/dirs.py "$work/treedirs/"
cp looseread/read.py "$work/looseread/"
mkdir "$work/branchtip" "$work/directref"
cp branchtip/tip.py "$work/branchtip/"
cp directref/branch.py "$work/directref/"
cp branchinstall/files.py "$work/branchinstall/"
cp exportreceipt/{test.py,files.py} "$work/exportreceipt/"
cd "$work/exportreceipt"
PYTHONPATH="$work" python3 -u test.py
