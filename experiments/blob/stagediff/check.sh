#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp stagediff/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" stagediff/src/lib.rt' EXIT
    sed -i 's/true,65/true,68/' stagediff/src/lib.rt
    if cmp -s stagediff/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //stagediff:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //stagediff:stagediff failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.status' "$work/result"
    echo "PASS proof rejects marking an addition as a deletion"
    exit
fi
packages=(stagediff indexlookup indexsnapshot looseread listtree commitlink directref headref)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
helpers=(indexfile/verify.py indexsnapshot/snapshot.py indexlookup/lookup.py looseread/read.py
    listtree/cli.py commitlink/resolve.py directref/branch.py headref/head.py stagediff/{diff.py,test.py})
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexfile,indexsnapshot,frames,unframe,loosepath,looseread,indexencode,indexsequence,indexpaths,oidcodec,indexlookup,trees,commits,commitlink,listtree,directref,headref,stagediff}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    "${helpers[@]}" stagediff/check.sh
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS eight tested executables match their verdicts"
cd "$work/stagediff"
python3 -u test.py
