#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp largerestore/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" largerestore/src/lib.rt' EXIT
    sed -i 's/largelevel::verify.*/true/' largerestore/src/lib.rt
    if cmp -s largerestore/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //largerestore:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //largerestore:largerestore failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    echo "PASS proof rejects skipping the blob check"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //largerestore:candidate //ancestorfile:candidate //stagebatch:candidate //ancestorpath:candidate //treepath:candidate //largeblob:candidate //stagedbranch:candidate //directref:candidate //refupdate:candidate //stagedcommit:candidate //commitwrite:candidate //largelevel:candidate //nestedtree:candidate //treewrite:candidate //treegroup:candidate //largeadd:candidate //largewrite:candidate //looseread:candidate //indexinstall:candidate //indexsnapshot:candidate //indexwrite:candidate //indexupdate:candidate
fi
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexencode,indexsequence,indexpaths,indexwrite,indexfile,indexinstall,indexsnapshot,indexupdate,frames,unframe,loosepath,looseread,addfile,largeblob,largewrite,largeadd,treegroup,trees,treewrite,nestedtree,oidcodec,largelevel,commits,directref,makecommit,commitwrite,stagedcommit,headref,refupdate,selfsnapshot,advance,stagedbranch,branchtip,readhead,commitlink,listtree,treepath,chaincheck,ancestor,rebuild,ancestorpath,ancestorfile,stagebatch,batchcheck,indexlookup,unstage,restorefrom,largerestore}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexinstall/{main.rs,install.py} indexsnapshot/{main.rs,snapshot.py} indexwrite/{main.rs,emit.py} indexupdate/{main.rs,update.py} loosewrite/write.py largewrite/{cli.py,main.rs} largeblob/cli.py treepath/cli.py looseread/{main.rs,read.py} largeadd/{main.rs,add.py} treegroup/main.rs indexfile/verify.py treewrite/main.rs nestedtree/{main.rs,nested.py} largelevel/{main.rs,write.py} commitwrite/main.rs stagedcommit/main.rs directref/{main.rs,branch.py} refupdate/{main.rs,update.py} stagedbranch/{main.rs,publish.py} treepath/main.rs largeblob/main.rs branchtip/tip.py ancestorpath/{main.rs,cli.py} ancestorfile/main.rs stagebatch/main.rs indexremove/remove.py largerestore/{main.rs,restore.py,test.py,check.sh}
for package in largerestore ancestorfile stagebatch ancestorpath treepath largeblob stagedbranch directref refupdate stagedcommit commitwrite largelevel nestedtree treewrite treegroup largeadd largewrite looseread indexupdate indexinstall indexsnapshot indexwrite; do
    mkdir "$work/$package"
    sha256sum bazel-bin/"$package"/{candidate,candidate.verdict,"$package".theorem}
    cp bazel-bin/"$package"/candidate "$work/$package/"
    cmp "$work/$package/candidate" bazel-bin/"$package"/candidate.verdict
done
echo "PASS all twenty-two tested executables match their verdicts"
cp indexinstall/install.py "$work/indexinstall/"
cp indexsnapshot/snapshot.py "$work/indexsnapshot/"
cp indexwrite/emit.py "$work/indexwrite/"
cp indexupdate/update.py "$work/indexupdate/"
mkdir "$work"/{branchtip,loosewrite}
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
cp directref/branch.py "$work/directref/"
cp refupdate/update.py "$work/refupdate/"
cp branchtip/tip.py "$work/branchtip/"
cp --parents indexremove/remove.py largerestore/{test.py,restore.py} "$work/"
cp ancestorpath/cli.py "$work/ancestorpath/"
cp stagedbranch/publish.py "$work/stagedbranch/"
cp largelevel/write.py "$work/largelevel/"
cp largeadd/add.py "$work/largeadd/"
cd "$work/largerestore"
python3 -Bu test.py
