#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkedhistory/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkedhistory/src/lib.rt' EXIT
    sed -i 's/same(\&actual,chosen)/true/' linkedhistory/src/lib.rt
    if cmp -s linkedhistory/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkedhistory:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkedhistory:linkedhistory failed' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects ignoring the selected revision"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //linkedhistory:candidate //linkedpath:candidate //linkedancestor:candidate //treepath:candidate //largeblob:candidate //linkedhead:candidate //looseread:candidate
fi
sha256sum build/rattle /git/git {loosepath,blob,directref,headref,currentbranch,linkedbranch,linkedstage,linkedhead,commits,commitlink,frames,unframe,looseread,readhead,linkedtree,listtree,trees,oidcodec,treepath,largeblob,linkedpath,rebuild,showfile,ancestor,chaincheck,linkedancestor,linkedhistory}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} linkedhistory/{test.py,check.sh}
for p in linkedhistory linkedpath linkedancestor treepath largeblob linkedhead looseread; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS seven executables match their verdicts"
for f in linkedhistory/cli.py linkedancestor/cli.py treepath/cli.py largeblob/cli.py linkedhead/cli.py looseread/read.py; do
    sha256sum "$f"
    cp "$f" "$work/$f"
done
cp linkedhistory/test.py "$work/linkedhistory/"
cd "$work/linkedhistory"
python3 -Bu test.py
