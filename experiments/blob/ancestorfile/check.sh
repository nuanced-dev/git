#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp ancestorfile/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" ancestorfile/src/lib.rt' EXIT
    sed -i 's/n < 32/n < 33/' ancestorfile/src/lib.rt
    if cmp -s ancestorfile/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //ancestorfile:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //ancestorfile:ancestorfile failed' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects admitting distance 32"
    exit
fi
packages=(ancestorfile ancestor headref directref showfile commitlink treelink looseread)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
sha256sum build/rattle /git/git {blob,frames,unframe,loosepath,looseread,trees,commits,treelink,commitlink,showfile,directref,headref,rebuild,ancestor,ancestorfile}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    ancestor/{main.rs,history.py} looseread/{main.rs,read.py} directref/{main.rs,branch.py} headref/{main.rs,head.py} \
    {commitlink,treelink}/{main.rs,resolve.py} showfile/{main.rs,show.py} ancestorfile/{main.rs,cli.py,test.py,check.sh} \
    bazel-bin/{ancestorfile,ancestor,headref,directref,showfile,commitlink,treelink,looseread}/{candidate,candidate.verdict} bazel-bin/ancestorfile/ancestorfile.theorem
for p in "${packages[@]}"; do
    mkdir "$work/$p"
    cp bazel-bin/$p/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/$p/candidate.verdict
    echo "PASS $p executable matches its verdict"
done
cp --parents ancestor/history.py ancestorfile/{src/lib.rt,cli.py,test.py} headref/head.py directref/branch.py \
    showfile/show.py {treelink,commitlink}/resolve.py looseread/read.py "$work/"
cd "$work/ancestorfile"
python3 -u test.py
