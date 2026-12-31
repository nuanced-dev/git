#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkedmultistatus/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkedmultistatus/src/lib.rt' EXIT
    sed -i 's/linkedstatus::bound(line,p,r,i,a)/true/' linkedmultistatus/src/lib.rt
    if cmp -s linkedmultistatus/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkedmultistatus:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkedmultistatus:linkedmultistatus failed' "$work/result"
    grep -Fq 'specs.ordered' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fxq "found 1 error" "$work/result"
    echo "PASS proof rejects ignoring the per-path binding"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //linkedmultistatus:candidate //linkedstage:candidate //bigstage:candidate //linkedtree:candidate //treepath:candidate //largeblob:candidate //linkedhead:candidate //looseread:candidate
fi
sha256sum build/rattle /git/git {rebuild,loosepath,blob,directref,headref,currentbranch,linkedbranch,linkedstage,linkedhead,commits,commitlink,frames,unframe,looseread,readhead,linkedtree,listtree,trees,oidcodec,treepath,largeblob,linkedpath,linkedshow,bigstage,indexheader,indexentry,indexrecords,showfile,bigstatus,pathstatus,bigwork,stagediff,addfile,largewrite,linkedstatus,linkedmultistatus}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} linkedmultistatus/{test.py,check.sh}
for p in linkedmultistatus linkedstage bigstage linkedtree treepath largeblob linkedhead looseread; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS eight executables match their verdicts"
for f in linkedmultistatus/cli.py linkedstage/cli.py linkedtree/cli.py treepath/cli.py largeblob/cli.py linkedhead/cli.py looseread/read.py; do
    sha256sum "$f"
    cp "$f" "$work/$f"
done
cp "$work/linkedstage/candidate" "$work/linkedstage/linkedstage"
cp "$work/bigstage/candidate" "$work/linkedstage/bigstage"
cp linkedmultistatus/test.py "$work/linkedmultistatus/"
cd "$work/linkedmultistatus"
python3 -Bu test.py
