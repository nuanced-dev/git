#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkeddeletedstatus/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkeddeletedstatus/src/lib.rt' EXIT
    sed -i 's/absent(p,names)/true/' linkeddeletedstatus/src/lib.rt
    if cmp -s linkeddeletedstatus/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkeddeletedstatus:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkeddeletedstatus:linkeddeletedstatus failed' "$work/result"
    grep -Fq 'specs.deleted' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fxq "found 1 error" "$work/result"
    echo "PASS proof rejects ignoring index absence"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //linkeddirstatus:candidate //linkedfiles:candidate //recursivetree:candidate //linkeddeletedstatus:candidate //linkedstage:candidate //bigstage:candidate //linkedtree:candidate //treepath:candidate //largeblob:candidate //linkedhead:candidate //looseread:candidate
fi
sha256sum build/rattle /git/git {linkeddirstatus,linkedmultistatus,linkedfiles,dirstatus,dirfiles,recursivetree,rebuild,loosepath,blob,directref,headref,currentbranch,linkedbranch,linkedstage,linkedhead,commits,commitlink,frames,unframe,looseread,readhead,linkedtree,listtree,trees,oidcodec,treepath,largeblob,linkedpath,linkedshow,bigstage,indexheader,indexentry,indexrecords,showfile,bigstatus,pathstatus,bigwork,stagediff,addfile,largewrite,linkedstatus,linkeddeletedstatus}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} linkeddeletedstatus/{test.py,check.sh}
for p in linkeddirstatus linkedfiles recursivetree linkeddeletedstatus linkedstage bigstage linkedtree treepath largeblob linkedhead looseread; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS eleven executables match their verdicts"
mkdir "$work/linkedmultistatus"
for f in linkeddirstatus/cli.py linkedfiles/cli.py linkedmultistatus/cli.py linkeddeletedstatus/cli.py linkedstage/cli.py linkedtree/cli.py treepath/cli.py largeblob/cli.py linkedhead/cli.py looseread/read.py; do
    sha256sum "$f"
    cp "$f" "$work/$f"
done
cp "$work/linkedstage/candidate" "$work/linkedstage/linkedstage"
cp "$work/bigstage/candidate" "$work/linkedstage/bigstage"
cp linkeddeletedstatus/test.py "$work/linkeddeletedstatus/"
cd "$work/linkeddeletedstatus"
python3 -Bu test.py
