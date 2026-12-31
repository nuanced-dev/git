#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp checkoutall/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" checkoutall/src/lib.rt' EXIT
    sed -i 's|same(i,j)|same(i,i)|' checkoutall/src/lib.rt
    if cmp -s checkoutall/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //checkoutall:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //checkoutall:checkoutall failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.aligned' "$work/result"
    echo "PASS proof rejects ignoring object ID substitution"
    exit
fi
bash /tmp/build.sh //checkoutall:candidate //checkoutfile:candidate //looseread:candidate //indexsnapshot:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexfile,indexsnapshot,frames,unframe,loosepath,looseread,indexencode,indexsequence,indexpaths,oidcodec,indexlookup,addfile,checkoutfile,checkoutall}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexfile/verify.py indexsnapshot/{main.rs,snapshot.py} looseread/{main.rs,read.py} indexlookup/lookup.py checkoutfile/{main.rs,export.py} checkoutall/{main.rs,export.py,test.py,check.sh}
for package in checkoutall checkoutfile looseread indexsnapshot; do
    mkdir "$work/$package"
    sha256sum bazel-bin/"$package"/{candidate,candidate.verdict,"$package".theorem}
    cp bazel-bin/"$package"/candidate "$work/$package/"
    cmp "$work/$package/candidate" bazel-bin/"$package"/candidate.verdict
done
echo "PASS four tested executables match their verdicts"
mkdir "$work/indexfile" "$work/indexlookup"
cp indexfile/verify.py "$work/indexfile/"
cp indexsnapshot/snapshot.py "$work/indexsnapshot/"
cp looseread/read.py "$work/looseread/"
cp indexlookup/lookup.py "$work/indexlookup/"
cp checkoutfile/export.py "$work/checkoutfile/"
cp checkoutall/{export.py,test.py} "$work/checkoutall/"
cp --parents checkoutall/src/lib.rt "$work/"
cd "$work/checkoutall"
python3 -u test.py
