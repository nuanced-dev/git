#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkedpairstatus/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkedpairstatus/src/lib.rt' EXIT
    sed -i 's/linkedstatus::bound(line,q,s,j,b)/true/' linkedpairstatus/src/lib.rt
    if cmp -s linkedpairstatus/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkedpairstatus:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkedpairstatus:linkedpairstatus failed' "$work/result"
    grep -Fq 'specs.ordered' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fxq "found 1 error" "$work/result"
    echo "PASS proof rejects ignoring the second binding"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //linkedpairstatus:candidate //linkedstage:candidate //bigstage:candidate //linkedtree:candidate //treepath:candidate //largeblob:candidate //linkedhead:candidate //looseread:candidate
fi
sha256sum build/rattle /git/git {loosepath,blob,directref,headref,currentbranch,linkedbranch,linkedstage,linkedhead,commits,commitlink,frames,unframe,looseread,readhead,linkedtree,listtree,trees,oidcodec,treepath,largeblob,linkedpath,linkedshow,bigstage,indexheader,indexentry,indexrecords,showfile,bigstatus,pathstatus,bigwork,stagediff,addfile,largewrite,linkedstatus,linkedpairstatus}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} linkedpairstatus/{test.py,check.sh}
for p in linkedpairstatus linkedstage bigstage linkedtree treepath largeblob linkedhead looseread; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS eight executables match their verdicts"
for f in linkedpairstatus/cli.py linkedstage/cli.py linkedtree/cli.py treepath/cli.py largeblob/cli.py linkedhead/cli.py looseread/read.py; do
    sha256sum "$f"
    cp "$f" "$work/$f"
done
cp "$work/linkedstage/candidate" "$work/linkedstage/linkedstage"
cp "$work/bigstage/candidate" "$work/linkedstage/bigstage"
cp linkedpairstatus/test.py "$work/linkedpairstatus/"
cd "$work/linkedpairstatus"
python3 -Bu test.py
