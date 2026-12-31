#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp stagebuild/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" stagebuild/src/lib.rt' EXIT
    sed -i 's/same(b,c)/same(b,b)/' stagebuild/src/lib.rt
    if cmp -s stagebuild/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //stagebuild:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //stagebuild:stagebuild failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.exported' "$work/result"
    echo "PASS proof rejects ignoring changes to exported bytes"
    exit
fi
packages=(addfile loosewrite looseread indexupdate indexinstall indexsnapshot indexwrite
    initrepo stagepath stagebatch checkedbatch blobguard checkoutfile checkoutall stagebuild)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexencode,indexsequence,indexpaths,indexwrite,indexfile,indexinstall,indexsnapshot,indexupdate,frames,unframe,loosepath,looseread,loosewrite,addfile,directref,headref,initrepo,checkoutfile,checkoutall,indexremove,stagepath,stagebatch,oidcodec,indexlookup,batchcheck,checkedbatch,blobguard,rebuild,stagebuild}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt}
for p in "${packages[@]}"; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS ${#packages[@]} tested executables match their verdicts"
mkdir "$work/indexfile" "$work/indexlookup"
for f in indexinstall/install.py indexsnapshot/snapshot.py indexwrite/emit.py indexupdate/update.py \
    indexfile/verify.py loosewrite/write.py looseread/read.py addfile/add.py indexlookup/lookup.py \
    checkoutfile/export.py checkoutall/export.py initrepo/init.py stagepath/stage.py \
    blobguard/batch.py stagebuild/{test.py,check.sh}; do
    sha256sum "$f"
    cp "$f" "$work/$f"
done
cp -r stagebuild/{src,proofs,specs,main.rs,BUILD.bazel} "$work/stagebuild/"
cd "$work/stagebuild"
python3 -u test.py
