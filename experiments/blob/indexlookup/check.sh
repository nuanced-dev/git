#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp indexlookup/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" indexlookup/src/lib.rt' EXIT
    sed -i 's/true,\*oid/true,*name/' indexlookup/src/lib.rt
    if cmp -s indexlookup/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //indexlookup:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //indexlookup:indexlookup failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.exact' "$work/result"
    echo "PASS proof rejects returning a path as an object ID"
    exit
fi
bash /tmp/build.sh //indexlookup:candidate //looseread:candidate //indexsnapshot:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexfile,indexsnapshot,frames,unframe,loosepath,looseread,indexencode,indexsequence,indexpaths,oidcodec,indexlookup}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexfile/verify.py indexsnapshot/{main.rs,snapshot.py} looseread/{main.rs,read.py} indexlookup/{main.rs,lookup.py,test.py,check.sh}
for package in indexlookup looseread indexsnapshot; do
    mkdir "$work/$package"
    sha256sum bazel-bin/"$package"/{candidate,candidate.verdict,"$package".theorem}
    cp bazel-bin/"$package"/candidate "$work/$package/"
    cmp "$work/$package/candidate" bazel-bin/"$package"/candidate.verdict
done
echo "PASS three tested executables match their verdicts"
mkdir "$work/indexfile"
cp indexfile/verify.py "$work/indexfile/"
cp indexsnapshot/snapshot.py "$work/indexsnapshot/"
cp looseread/read.py "$work/looseread/"
cp indexlookup/{test.py,lookup.py} "$work/indexlookup/"
cd "$work/indexlookup"
python3 -u test.py
