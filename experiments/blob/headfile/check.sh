#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp headfile/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" headfile/src/lib.rt' EXIT
    sed -i 's/HEAD:/HEAD./' headfile/src/lib.rt
    if cmp -s headfile/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //headfile:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //headfile:headfile failed' "$work/result"
    grep -Fq 'specs.supported' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects changing the HEAD separator"
    exit
fi
packages=(headfile headref directref showfile commitlink treelink looseread)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
sha256sum build/rattle /git/git {blob,frames,unframe,loosepath,looseread,trees,commits,treelink,commitlink,showfile,directref,headref,headfile}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    looseread/{main.rs,read.py} directref/{main.rs,branch.py} headref/{main.rs,head.py} \
    {commitlink,treelink}/{main.rs,resolve.py} showfile/{main.rs,show.py} headfile/{main.rs,cli.py,test.py,check.sh} \
    bazel-bin/{headfile,headref,directref,showfile,commitlink,treelink,looseread}/{candidate,candidate.verdict} bazel-bin/headfile/headfile.theorem
for p in "${packages[@]}"; do
    mkdir "$work/$p"
    cp bazel-bin/$p/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/$p/candidate.verdict
    echo "PASS $p executable matches its verdict"
done
cp --parents headfile/{src/lib.rt,cli.py,test.py} headref/head.py directref/branch.py \
    showfile/show.py {treelink,commitlink}/resolve.py looseread/read.py "$work/"
cd "$work/headfile"
python3 -u test.py
