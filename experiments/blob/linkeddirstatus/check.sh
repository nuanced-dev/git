#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkeddirstatus/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkeddirstatus/src/lib.rt' EXIT
    sed -i 's/dirstatus::matches(prefix,p,true)/true/' linkeddirstatus/src/lib.rt
    if cmp -s linkeddirstatus/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkeddirstatus:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkeddirstatus:linkeddirstatus failed' "$work/result"
    grep -Fq 'specs.listed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fxq "found 1 error" "$work/result"
    echo "PASS proof rejects ignoring directory membership"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //linkedfiles:candidate //recursivetree:candidate //linkeddirstatus:candidate //linkedstage:candidate //bigstage:candidate //linkedtree:candidate //treepath:candidate //largeblob:candidate //linkedhead:candidate //looseread:candidate
fi
sha256sum build/rattle /git/git {linkedmultistatus,linkedfiles,dirstatus,dirfiles,recursivetree,rebuild,loosepath,blob,directref,headref,currentbranch,linkedbranch,linkedstage,linkedhead,commits,commitlink,frames,unframe,looseread,readhead,linkedtree,listtree,trees,oidcodec,treepath,largeblob,linkedpath,linkedshow,bigstage,indexheader,indexentry,indexrecords,showfile,bigstatus,pathstatus,bigwork,stagediff,addfile,largewrite,linkedstatus,linkeddirstatus}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} linkeddirstatus/{test.py,check.sh}
for p in linkedfiles recursivetree linkeddirstatus linkedstage bigstage linkedtree treepath largeblob linkedhead looseread; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS ten executables match their verdicts"
mkdir "$work/linkedmultistatus"
for f in linkedfiles/cli.py linkedmultistatus/cli.py linkeddirstatus/cli.py linkedstage/cli.py linkedtree/cli.py treepath/cli.py largeblob/cli.py linkedhead/cli.py looseread/read.py; do
    sha256sum "$f"
    cp "$f" "$work/$f"
done
cp "$work/linkedstage/candidate" "$work/linkedstage/linkedstage"
cp "$work/bigstage/candidate" "$work/linkedstage/bigstage"
cp linkeddirstatus/test.py "$work/linkeddirstatus/"
cd "$work/linkeddirstatus"
python3 -Bu test.py
