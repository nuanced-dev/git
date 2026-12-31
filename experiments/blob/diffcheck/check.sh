#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp diffcheck/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" diffcheck/src/lib.rt' EXIT
    sed -i 's/same(id,v)/true/' diffcheck/src/lib.rt
    if cmp -s diffcheck/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //diffcheck:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //diffcheck:diffcheck failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.project' "$work/result"
    echo "PASS proof rejects ignoring a source ID"
    exit
fi
packages=(trackedpaths treefiles diffcheck ancestor looseread listtree commitlink directref headref)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
helpers=(trackedpaths/paths.py treefiles/cli.py ancestor/history.py looseread/read.py
    listtree/cli.py commitlink/resolve.py directref/branch.py headref/head.py diffcheck/{diff.py,test.py})
sha256sum build/rattle /git/git {blob,showfile,frames,unframe,loosepath,looseread,oidcodec,trees,commits,commitlink,listtree,directref,headref,rebuild,ancestor,stagediff,revisiondiff,indexentry,indexheader,indexrecords,indexencode,indexsequence,indexpaths,trackedpaths,treefiles,treediff,diffcheck}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    "${helpers[@]}" diffcheck/check.sh
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS nine tested executables match their verdicts"
cd "$work/diffcheck"
python3 -u test.py
