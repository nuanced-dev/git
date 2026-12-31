#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp newbranch/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" newbranch/src/lib.rt' EXIT
    sed -i 's/same(proposed,reference)/true/' newbranch/src/lib.rt
    if cmp -s newbranch/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //newbranch:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //newbranch:newbranch failed' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq "found 1 error" "$work/result"
    echo "PASS proof rejects ignoring the proposed ref bytes"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //newbranch:candidate //linkedattach:candidate //linkedhead:candidate //looseread:candidate
fi
helpers=(linkedattach/cli.py newbranch/{test.py,check.sh,cli.py} linkedhead/cli.py looseread/read.py)
sha256sum build/rattle /git/git {loosepath,blob,directref,headref,currentbranch,linkedbranch,linkedstage,linkedhead,unframe,frames,looseread,newbranch,linkedattach}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
cp --parents "${helpers[@]}" "$work/"
for p in newbranch linkedattach linkedhead looseread; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS four executables match their verdicts"
cd "$work/newbranch"
python3 -Bu test.py
