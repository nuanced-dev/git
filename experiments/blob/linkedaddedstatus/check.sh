#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkedaddedstatus/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkedaddedstatus/src/lib.rt' EXIT
    sed -i 's/absent(p,names)/true/' linkedaddedstatus/src/lib.rt
    if cmp -s linkedaddedstatus/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkedaddedstatus:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkedaddedstatus:linkedaddedstatus failed' "$work/result"
    grep -Fq 'specs.added' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fxq "found 1 error" "$work/result"
    echo "PASS proof rejects ignoring HEAD absence"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //linkeddeletedstatus:candidate //linkeddirstatus:candidate //linkedfiles:candidate //recursivetree:candidate //linkedaddedstatus:candidate //linkedstage:candidate //bigstage:candidate //linkedtree:candidate //treepath:candidate //largeblob:candidate //linkedhead:candidate //looseread:candidate
fi
sha256sum build/rattle /git/git {linkeddeletedstatus,linkeddirstatus,linkedmultistatus,linkedfiles,dirstatus,dirfiles,recursivetree,rebuild,loosepath,blob,directref,headref,currentbranch,linkedbranch,linkedstage,linkedhead,commits,commitlink,frames,unframe,looseread,readhead,linkedtree,listtree,trees,oidcodec,treepath,largeblob,linkedpath,linkedshow,bigstage,indexheader,indexentry,indexrecords,showfile,bigstatus,pathstatus,bigwork,stagediff,addfile,largewrite,linkedstatus,linkedaddedstatus}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} linkedaddedstatus/{test.py,check.sh}
for p in linkeddeletedstatus linkeddirstatus linkedfiles recursivetree linkedaddedstatus linkedstage bigstage linkedtree treepath largeblob linkedhead looseread; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS twelve executables match their verdicts"
mkdir "$work/linkedmultistatus"
for f in linkeddeletedstatus/cli.py linkeddirstatus/cli.py linkedfiles/cli.py linkedmultistatus/cli.py linkedaddedstatus/cli.py linkedstage/cli.py linkedtree/cli.py treepath/cli.py largeblob/cli.py linkedhead/cli.py looseread/read.py; do
    sha256sum "$f"
    cp "$f" "$work/$f"
done
cp "$work/linkedstage/candidate" "$work/linkedstage/linkedstage"
cp "$work/bigstage/candidate" "$work/linkedstage/bigstage"
cp linkedaddedstatus/test.py "$work/linkedaddedstatus/"
cd "$work/linkedaddedstatus"
python3 -Bu test.py
