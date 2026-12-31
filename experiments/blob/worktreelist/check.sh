#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp worktreelist/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" worktreelist/src/lib.rt' EXIT
    sed -i 's/\[ 0,0 ]/[ 0,10 ]/' worktreelist/src/lib.rt
    if cmp -s worktreelist/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //worktreelist:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //worktreelist:worktreelist failed' "$work/result"
    grep -Fq 'specs.attached' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    test "$(grep -c "^error:" "$work/result")" = 1
    echo "PASS proof rejects changing the attached record terminator"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //worktreelist:candidate //linkedattach:candidate //linkedcreate:candidate //linkedhead:candidate //looseread:candidate
fi
helpers=(linkedattach/cli.py linkedcreate/cli.py worktreelist/{test.py,check.sh,cli.py} linkedhead/cli.py looseread/read.py)
sha256sum build/rattle /git/git {loosepath,blob,directref,headref,currentbranch,linkedbranch,linkedstage,linkedhead,unframe,frames,looseread,linkedcreate,linkedattach,worktreelist}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
cp --parents "${helpers[@]}" "$work/"
for p in linkedattach linkedcreate worktreelist linkedhead looseread; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS five executables match their verdicts"
cd "$work/worktreelist"
python3 -Bu test.py
