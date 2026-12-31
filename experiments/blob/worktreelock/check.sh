#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp worktreelock/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" worktreelock/src/lib.rt' EXIT
    sed -i 's/\[0,0]/[0,10]/' worktreelock/src/lib.rt
    if cmp -s worktreelock/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //worktreelock:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //worktreelock:worktreelock failed' "$work/result"
    grep -Fq 'specs.explained' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    test "$(grep -c "^error:" "$work/result")" = 1
    echo "PASS proof rejects changing the lock field terminator"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //worktreelock:candidate //worktreelist:candidate //linkedattach:candidate //linkedcreate:candidate //linkedhead:candidate //looseread:candidate
fi
helpers=(linkedattach/cli.py linkedcreate/cli.py worktreelock/{test.py,check.sh,cli.py} linkedhead/cli.py looseread/read.py)
sha256sum build/rattle /git/git {loosepath,blob,directref,headref,currentbranch,linkedbranch,linkedstage,linkedhead,unframe,frames,looseread,linkedcreate,linkedattach,worktreelist,worktreelock}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
cp --parents "${helpers[@]}" "$work/"
mkdir "$work/worktreelist"
for p in worktreelist linkedattach linkedcreate worktreelock linkedhead looseread; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS six executables match their verdicts"
cd "$work/worktreelock"
python3 -Bu test.py
