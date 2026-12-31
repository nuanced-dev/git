#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp selfsnapshot/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" selfsnapshot/src/lib.rt' EXIT
    sed -i 's/same(p,parent)/same(p,p)/' selfsnapshot/src/lib.rt
    if cmp -s selfsnapshot/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //selfsnapshot:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //selfsnapshot:selfsnapshot failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.matches' "$work/result"
    echo "PASS proof rejects ignoring the requested parent"
    exit
fi
packages=(addfile loosewrite looseread indexupdate indexinstall indexsnapshot indexwrite
    treegroup treewrite nestedtree commitwrite makecommit showfile commitlink treelink selfsnapshot)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexencode,indexsequence,indexpaths,indexwrite,indexfile,indexinstall,indexsnapshot,indexupdate,frames,unframe,loosepath,looseread,loosewrite,addfile,treegroup,trees,treewrite,nestedtree,commits,commitwrite,makecommit,commitlink,treelink,selfsnapshot}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt}
for p in "${packages[@]}"; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS ${#packages[@]} tested executables match their verdicts"
mkdir "$work/indexfile"
for f in indexinstall/install.py indexsnapshot/snapshot.py indexwrite/emit.py indexupdate/update.py \
    indexfile/verify.py loosewrite/write.py looseread/read.py addfile/add.py nestedtree/nested.py \
    makecommit/create.py showfile/show.py {commitlink,treelink}/resolve.py selfsnapshot/{run.py,test.py,check.sh}; do
    sha256sum "$f"
    cp "$f" "$work/$f"
done
for p in treewrite commitwrite; do cp loosewrite/write.py "$work/$p/"; done
cp -r selfsnapshot/{src,proofs,specs,main.rs,BUILD.bazel} "$work/selfsnapshot/"
cd "$work/selfsnapshot"
python3 -u test.py
