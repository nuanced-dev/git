#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp unborn/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" unborn/src/lib.rt' EXIT
    sed -i "s/if !valid { return 0;/if !valid { return 1;/" unborn/src/lib.rt
    if cmp -s unborn/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //unborn:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //unborn:unborn failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.unborn' "$work/result"
    echo "PASS proof rejects treating a malformed branch as unborn"
    exit
fi
packages=(unborn initrepo repostatus pathstatus trackedpaths treefiles listfiles stagediff workdiff indexlookup indexsnapshot looseread listtree commitlink directref headref)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
helpers=(indexfile/verify.py indexsnapshot/snapshot.py indexlookup/lookup.py looseread/read.py
    listtree/cli.py commitlink/resolve.py directref/branch.py headref/head.py {stagediff,workdiff}/diff.py pathstatus/status.py trackedpaths/paths.py treefiles/cli.py listfiles/cli.py initrepo/init.py repostatus/status.py unborn/{status.py,test.py})
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexfile,indexsnapshot,frames,unframe,loosepath,looseread,indexencode,indexsequence,indexpaths,oidcodec,indexlookup,trees,commits,commitlink,listtree,directref,headref,stagediff,workdiff,pathstatus,trackedpaths,treefiles,listfiles,initrepo,repostatus,unborn}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    "${helpers[@]}" unborn/check.sh
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS sixteen tested executables match their verdicts"
cd "$work/unborn"
python3 -u test.py
