#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp pathstatus/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" pathstatus/src/lib.rt' EXIT
    sed -i 's/x,y,32/y,x,32/' pathstatus/src/lib.rt
    if cmp -s pathstatus/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //pathstatus:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //pathstatus:pathstatus failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.row' "$work/result"
    echo "PASS proof rejects swapping index and worktree columns"
    exit
fi
packages=(pathstatus stagediff workdiff indexlookup indexsnapshot looseread listtree commitlink directref headref)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
helpers=(indexfile/verify.py indexsnapshot/snapshot.py indexlookup/lookup.py looseread/read.py
    listtree/cli.py commitlink/resolve.py directref/branch.py headref/head.py {stagediff,workdiff}/diff.py pathstatus/{status.py,test.py})
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexfile,indexsnapshot,frames,unframe,loosepath,looseread,indexencode,indexsequence,indexpaths,oidcodec,indexlookup,trees,commits,commitlink,listtree,directref,headref,stagediff,workdiff,pathstatus}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    "${helpers[@]}" pathstatus/check.sh
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS ten tested executables match their verdicts"
cd "$work/pathstatus"
python3 -u test.py
