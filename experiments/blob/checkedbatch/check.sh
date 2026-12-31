#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp checkedbatch/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" checkedbatch/src/lib.rt' EXIT
    sed -i 's/aligned(ps,es) \&\& //' checkedbatch/src/lib.rt
    if cmp -s checkedbatch/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //checkedbatch:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //checkedbatch:checkedbatch failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    echo "PASS proof rejects omission of the original path check"
    exit
fi
bash /tmp/build.sh //checkedbatch:candidate //stagebatch:candidate //stagepath:candidate //addfile:candidate //loosewrite:candidate //looseread:candidate //indexinstall:candidate //indexsnapshot:candidate //indexwrite:candidate //indexupdate:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexencode,indexsequence,indexpaths,indexwrite,indexfile,indexinstall,indexsnapshot,indexupdate,frames,unframe,loosepath,looseread,loosewrite,addfile,indexremove,stagepath,stagebatch,oidcodec,indexlookup,batchcheck,checkedbatch}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexinstall/{main.rs,install.py} indexsnapshot/{main.rs,snapshot.py} indexwrite/{main.rs,emit.py} indexupdate/{main.rs,update.py} loosewrite/{main.rs,write.py} looseread/{main.rs,read.py} addfile/{main.rs,add.py} stagepath/{main.rs,stage.py} stagebatch/main.rs checkedbatch/{main.rs,batch.py,test.py,check.sh}
for package in checkedbatch stagebatch stagepath addfile loosewrite looseread indexupdate indexinstall indexsnapshot indexwrite; do
    mkdir "$work/$package"
    sha256sum bazel-bin/"$package"/{candidate,candidate.verdict,"$package".theorem}
    cp bazel-bin/"$package"/candidate "$work/$package/"
    cmp "$work/$package/candidate" bazel-bin/"$package"/candidate.verdict
done
echo "PASS all ten tested executables match their verdicts"
cp indexinstall/install.py "$work/indexinstall/"
cp indexsnapshot/snapshot.py "$work/indexsnapshot/"
cp indexwrite/emit.py "$work/indexwrite/"
cp indexupdate/update.py "$work/indexupdate/"
cp loosewrite/write.py "$work/loosewrite/"
cp looseread/read.py "$work/looseread/"
cp addfile/add.py "$work/addfile/"
cp stagepath/stage.py "$work/stagepath/"
cp checkedbatch/{test.py,batch.py,src/lib.rt,specs/Lib.antt} "$work/checkedbatch/"
cd "$work/checkedbatch"
python3 -u test.py
