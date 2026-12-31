#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp decoderbuild/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" decoderbuild/src/lib.rt' EXIT
    sed -i 's/same(b,c)/same(b,b)/' decoderbuild/src/lib.rt
    if cmp -s decoderbuild/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //decoderbuild:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //decoderbuild:decoderbuild failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'zs.now' "$work/result"
    echo "PASS proof rejects ignoring changes to build inputs"
    exit
fi
if [[ ${1:-} != tested ]]; then
bash /tmp/build.sh //decoderbuild:candidate //largeexport:candidate //checkoutall:candidate //largerestore:candidate //ancestorfile:candidate //stagebatch:candidate //ancestorpath:candidate //treepath:candidate //largeblob:candidate //indexupdate:candidate //indexinstall:candidate //indexwrite:candidate //largecheckout:candidate //indexlookup:candidate //looseread:candidate //indexsnapshot:candidate
fi
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexfile,indexsnapshot,frames,unframe,loosepath,looseread,indexencode,indexsequence,indexpaths,oidcodec,indexlookup,addfile,largecheckout,decoderbuild,largeexport,checkoutall,checkoutfile,largeblob,largelevel,treepath,trees,listtree,commits,commitlink,directref,headref,branchtip,ancestor,chaincheck,readhead,rebuild,ancestorpath,unstage,restorefrom,largerestore,ancestorfile,stagebatch,batchcheck,indexinstall,indexupdate,indexwrite}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    largerestore/{main.rs,restore.py} ancestorfile/main.rs stagebatch/main.rs ancestorpath/{main.rs,cli.py} treepath/{main.rs,cli.py} largeblob/{main.rs,cli.py} indexupdate/{main.rs,update.py} indexinstall/{main.rs,install.py} indexwrite/{main.rs,emit.py} indexremove/remove.py directref/branch.py branchtip/tip.py indexfile/verify.py indexsnapshot/{main.rs,snapshot.py} looseread/{main.rs,read.py} indexlookup/{main.rs,lookup.py} largecheckout/{main.rs,export.py} checkoutall/main.rs largeexport/{main.rs,export.py} decoderbuild/{main.rs,test.py,check.sh}
for package in decoderbuild largeexport checkoutall largerestore ancestorfile stagebatch ancestorpath treepath largeblob indexupdate indexinstall indexwrite largecheckout indexlookup looseread indexsnapshot; do
    mkdir "$work/$package"
    sha256sum bazel-bin/"$package"/{candidate,candidate.verdict,"$package".theorem}
    cp bazel-bin/"$package"/candidate "$work/$package/"
    cmp "$work/$package/candidate" bazel-bin/"$package"/candidate.verdict
done
echo "PASS sixteen tested executables match their verdicts"
mkdir "$work/indexfile"
cp indexfile/verify.py "$work/indexfile/"
cp indexsnapshot/snapshot.py "$work/indexsnapshot/"
cp looseread/read.py "$work/looseread/"
cp indexlookup/lookup.py "$work/indexlookup/"
cp largecheckout/export.py "$work/largecheckout/"
cp largeexport/export.py "$work/largeexport/"
cp decoderbuild/test.py "$work/decoderbuild/"
cp --parents largerestore/restore.py ancestorpath/cli.py treepath/cli.py largeblob/cli.py indexupdate/update.py indexinstall/install.py indexwrite/emit.py indexremove/remove.py directref/branch.py branchtip/tip.py "$work/"
cd "$work/decoderbuild"
python3 -Bu test.py
