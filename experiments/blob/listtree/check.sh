#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp listtree/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" listtree/src/lib.rt' EXIT
    sed -i 's/\[9\]/[32]/' listtree/src/lib.rt
    if cmp -s listtree/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //listtree:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //listtree:listtree failed' "$work/result"
    grep -Fq 'specs.rows' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects replacing TAB with a space"
    exit
fi
bash /tmp/build.sh //listtree:candidate //looseread:candidate
sha256sum build/rattle /git/git {blob,frames,unframe,loosepath,looseread,trees,oidcodec,listtree}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    looseread/{main.rs,read.py} listtree/{main.rs,cli.py,test.py,check.sh} \
    bazel-bin/{listtree,looseread}/{candidate,candidate.verdict} bazel-bin/listtree/listtree.theorem
for p in listtree looseread; do
    mkdir "$work/$p"
    cp bazel-bin/$p/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/$p/candidate.verdict
    echo "PASS $p executable matches its verdict"
done
cp listtree/{cli.py,test.py} "$work/listtree/"
cp looseread/read.py "$work/looseread/"
cd "$work/listtree"
python3 -u test.py
