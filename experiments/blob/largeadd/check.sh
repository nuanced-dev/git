#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp largeadd/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" largeadd/src/lib.rt' EXIT
    sed -i 's/body.len() >= 100000/body.len() >= 99999/' largeadd/src/lib.rt
    if cmp -s largeadd/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //largeadd:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //largeadd:largeadd failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.allowed' "$work/result"
    echo "PASS proof rejects excluding a 99999-byte file"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //largeadd:candidate //largewrite:candidate //looseread:candidate //indexinstall:candidate //indexsnapshot:candidate //indexwrite:candidate //indexupdate:candidate
fi
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexencode,indexsequence,indexpaths,indexwrite,indexfile,indexinstall,indexsnapshot,indexupdate,frames,unframe,loosepath,looseread,addfile,largeblob,largewrite,largeadd}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexinstall/{main.rs,install.py} indexsnapshot/{main.rs,snapshot.py} indexwrite/{main.rs,emit.py} indexupdate/{main.rs,update.py} loosewrite/write.py largewrite/{cli.py,main.rs} largeblob/cli.py treepath/cli.py looseread/{main.rs,read.py} largeadd/{main.rs,add.py,test.py,check.sh}
for package in largeadd largewrite looseread indexupdate indexinstall indexsnapshot indexwrite; do
    mkdir "$work/$package"
    sha256sum bazel-bin/"$package"/{candidate,candidate.verdict,"$package".theorem}
    cp bazel-bin/"$package"/candidate "$work/$package/"
    cmp "$work/$package/candidate" bazel-bin/"$package"/candidate.verdict
done
echo "PASS all seven tested executables match their verdicts"
cp indexinstall/install.py "$work/indexinstall/"
cp indexsnapshot/snapshot.py "$work/indexsnapshot/"
cp indexwrite/emit.py "$work/indexwrite/"
cp indexupdate/update.py "$work/indexupdate/"
mkdir "$work"/{treepath,largeblob,loosewrite}
cp treepath/cli.py "$work/treepath/"
cp largeblob/cli.py "$work/largeblob/"
cp largewrite/cli.py "$work/largewrite/"
cp loosewrite/write.py "$work/loosewrite/"
cp looseread/read.py "$work/looseread/"
cp largeadd/{test.py,add.py,src/lib.rt} "$work/largeadd/"
cd "$work/largeadd"
python3 -Bu test.py
