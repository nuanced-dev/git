#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkedcreate/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkedcreate/src/lib.rt' EXIT
    sed -i 's/linkedstage::check(file,back,admin,marker,common)/true/' linkedcreate/src/lib.rt
    if cmp -s linkedcreate/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkedcreate:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkedcreate:linkedcreate failed' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects ignoring worktree links"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //linkedcreate:candidate //linkedhead:candidate //looseread:candidate
fi
helpers=(linkedcreate/{test.py,check.sh,cli.py} linkedhead/cli.py looseread/read.py)
sha256sum build/rattle /git/git {loosepath,blob,directref,headref,currentbranch,linkedbranch,linkedstage,linkedhead,unframe,frames,looseread,linkedcreate}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
cp --parents "${helpers[@]}" "$work/"
for p in linkedcreate linkedhead looseread; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS three executables match their verdicts"
cd "$work/linkedcreate"
python3 -Bu test.py
