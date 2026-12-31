#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp stagedcommit/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" stagedcommit/src/lib.rt' EXIT
    sed -i 's/make(tree,p,/make(tree,\&[],/' stagedcommit/src/lib.rt
    if cmp -s stagedcommit/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //stagedcommit:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //stagedcommit:stagedcommit failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.staged' "$work/result"
    echo "PASS proof rejects dropping the supplied parent"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //stagedcommit:candidate //commitwrite:candidate //largelevel:candidate //nestedtree:candidate //treewrite:candidate //treegroup:candidate //largeadd:candidate //largewrite:candidate //looseread:candidate //indexinstall:candidate //indexsnapshot:candidate //indexwrite:candidate //indexupdate:candidate
fi
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexencode,indexsequence,indexpaths,indexwrite,indexfile,indexinstall,indexsnapshot,indexupdate,frames,unframe,loosepath,looseread,addfile,largeblob,largewrite,largeadd,treegroup,trees,treewrite,nestedtree,oidcodec,largelevel,commits,directref,makecommit,commitwrite,stagedcommit}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexinstall/{main.rs,install.py} indexsnapshot/{main.rs,snapshot.py} indexwrite/{main.rs,emit.py} indexupdate/{main.rs,update.py} loosewrite/write.py largewrite/{cli.py,main.rs} largeblob/cli.py treepath/cli.py looseread/{main.rs,read.py} largeadd/{main.rs,add.py} treegroup/main.rs indexfile/verify.py treewrite/main.rs nestedtree/{main.rs,nested.py} largelevel/{main.rs,write.py} commitwrite/main.rs stagedcommit/{main.rs,create.py,test.py,check.sh}
for package in stagedcommit commitwrite largelevel nestedtree treewrite treegroup largeadd largewrite looseread indexupdate indexinstall indexsnapshot indexwrite; do
    mkdir "$work/$package"
    sha256sum bazel-bin/"$package"/{candidate,candidate.verdict,"$package".theorem}
    cp bazel-bin/"$package"/candidate "$work/$package/"
    cmp "$work/$package/candidate" bazel-bin/"$package"/candidate.verdict
done
echo "PASS all thirteen tested executables match their verdicts"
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
mkdir "$work/indexfile"
cp indexfile/verify.py "$work/indexfile/"
cp loosewrite/write.py "$work/treewrite/"
cp nestedtree/nested.py "$work/nestedtree/"
cp loosewrite/write.py "$work/commitwrite/"
cp stagedcommit/{test.py,create.py} "$work/stagedcommit/"
cp largelevel/write.py "$work/largelevel/"
cp largeadd/add.py "$work/largeadd/"
cd "$work/stagedcommit"
python3 -Bu test.py
