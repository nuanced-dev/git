#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp flattree/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" flattree/src/lib.rt' EXIT
    sed -i 's/n >= 10000/n >= 9999/' flattree/src/lib.rt
    if cmp -s flattree/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //flattree:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //flattree:flattree failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.allowed' "$work/result"
    echo "PASS proof rejects excluding a 9999-byte tree"
    exit
fi
bash /tmp/build.sh //flattree:candidate //treewrite:candidate //looseread:candidate //indexsnapshot:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexfile,indexsnapshot,frames,unframe,loosepath,looseread,loosewrite,trees,treewrite,flattree}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexfile/verify.py indexsnapshot/{main.rs,snapshot.py} treewrite/main.rs loosewrite/write.py looseread/{main.rs,read.py} flattree/{main.rs,flat.py,test.py,check.sh}
for package in flattree treewrite looseread indexsnapshot; do
    mkdir "$work/$package"
    sha256sum bazel-bin/"$package"/{candidate,candidate.verdict,"$package".theorem}
    cp bazel-bin/"$package"/candidate "$work/$package/"
    cmp "$work/$package/candidate" bazel-bin/"$package"/candidate.verdict
done
echo "PASS four tested executables match their verdicts"
mkdir "$work/indexfile"
cp indexfile/verify.py "$work/indexfile/"
cp indexsnapshot/snapshot.py "$work/indexsnapshot/"
cp loosewrite/write.py "$work/treewrite/"
cp looseread/read.py "$work/looseread/"
cp flattree/{test.py,flat.py} "$work/flattree/"
cd "$work/flattree"
python3 -u test.py
