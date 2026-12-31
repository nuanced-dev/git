#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkedpath/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkedpath/src/lib.rt' EXIT
    sed -i 's/same(root,id)/true/' linkedpath/src/lib.rt
    if cmp -s linkedpath/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkedpath:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkedpath:linkedpath failed' "$work/result"
    grep -Fq 'specs.selected' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects ignoring the root ID"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //linkedpath:candidate //linkedtree:candidate //treepath:candidate //largeblob:candidate //linkedhead:candidate //looseread:candidate
fi
sha256sum build/rattle /git/git {loosepath,blob,directref,headref,currentbranch,linkedbranch,linkedstage,linkedhead,commits,commitlink,frames,unframe,looseread,readhead,linkedtree,listtree,trees,oidcodec,treepath,largeblob,linkedpath}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} linkedpath/{test.py,check.sh}
for p in linkedpath linkedtree treepath largeblob linkedhead looseread; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS six executables match their verdicts"
for f in linkedpath/cli.py linkedtree/cli.py treepath/cli.py largeblob/cli.py linkedhead/cli.py looseread/read.py; do
    sha256sum "$f"
    cp "$f" "$work/$f"
done
cp linkedpath/test.py "$work/linkedpath/"
cd "$work/linkedpath"
python3 -Bu test.py
