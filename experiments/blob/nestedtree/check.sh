#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp nestedtree/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" nestedtree/src/lib.rt' EXIT
    sed -i 's/key(\*d,n/key(false,n/' nestedtree/src/lib.rt
    if cmp -s nestedtree/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //nestedtree:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //nestedtree:nestedtree failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.level' "$work/result"
    echo "PASS proof rejects treating directories as files for ordering"
    exit
fi
bash /tmp/build.sh //nestedtree:candidate //treewrite:candidate //looseread:candidate //indexsnapshot:candidate //treegroup:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexfile,indexsnapshot,indexencode,indexsequence,indexpaths,treegroup,frames,unframe,loosepath,looseread,loosewrite,trees,treewrite,nestedtree}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    treegroup/main.rs indexfile/verify.py indexsnapshot/{main.rs,snapshot.py} treewrite/main.rs loosewrite/write.py looseread/{main.rs,read.py} nestedtree/{main.rs,nested.py,test.py,check.sh}
for package in nestedtree treewrite looseread indexsnapshot treegroup; do
    mkdir "$work/$package"
    sha256sum bazel-bin/"$package"/{candidate,candidate.verdict,"$package".theorem}
    cp bazel-bin/"$package"/candidate "$work/$package/"
    cmp "$work/$package/candidate" bazel-bin/"$package"/candidate.verdict
done
echo "PASS five tested executables match their verdicts"
mkdir "$work/indexfile"
cp indexfile/verify.py "$work/indexfile/"
cp indexsnapshot/snapshot.py "$work/indexsnapshot/"
cp loosewrite/write.py "$work/treewrite/"
cp looseread/read.py "$work/looseread/"
cp nestedtree/{test.py,nested.py} "$work/nestedtree/"
cd "$work/nestedtree"
python3 -u test.py
