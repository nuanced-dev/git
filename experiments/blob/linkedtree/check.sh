#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkedtree/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkedtree/src/lib.rt' EXIT
    sed -i 's/encode(tree,line)/encode(id,line)/' linkedtree/src/lib.rt
    if cmp -s linkedtree/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkedtree:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkedtree:linkedtree failed' "$work/result"
    grep -Fq 'specs.line' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects printing commit ID instead of tree ID"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //linkedtree:candidate //linkedhead:candidate //looseread:candidate
fi
sha256sum build/rattle /git/git {loosepath,blob,directref,headref,currentbranch,linkedbranch,linkedstage,linkedhead,commits,commitlink,frames,unframe,looseread,readhead,linkedtree}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} linkedtree/{test.py,check.sh}
for p in linkedtree linkedhead looseread; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS three executables match their verdicts"
for f in linkedtree/cli.py linkedhead/cli.py looseread/read.py; do
    sha256sum "$f"
    cp "$f" "$work/$f"
done
cp linkedtree/test.py "$work/linkedtree/"
cd "$work/linkedtree"
python3 -Bu test.py
