#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp showfile/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" showfile/src/lib.rt' EXIT
    sed -i 's/sep == 47/sep == 46/' showfile/src/lib.rt
    if cmp -s showfile/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //showfile:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //showfile:showfile failed' "$work/result"
    grep -Fq 'specs.path' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects changing slash to dot"
    exit
fi
bash /tmp/build.sh //showfile:candidate //commitlink:candidate //treelink:candidate //looseread:candidate
sha256sum build/rattle /git/git {blob,frames,unframe,loosepath,looseread,trees,commits,treelink,commitlink,showfile}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    looseread/{main.rs,read.py} {commitlink,treelink}/{main.rs,resolve.py} showfile/{main.rs,show.py,test.py,check.sh} \
    bazel-bin/{showfile,commitlink,treelink,looseread}/{candidate,candidate.verdict} bazel-bin/showfile/showfile.theorem
for p in showfile commitlink treelink looseread; do
    mkdir "$work/$p"
    cp bazel-bin/$p/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/$p/candidate.verdict
    echo "PASS $p executable matches its verdict"
done
cp commitlink/resolve.py "$work/commitlink/"
cp treelink/resolve.py "$work/treelink/"
cp showfile/{show.py,test.py} "$work/showfile/"
cp looseread/read.py "$work/looseread/"
cd "$work/showfile"
python3 -u test.py
