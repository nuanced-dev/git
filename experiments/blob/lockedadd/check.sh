#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp lockedadd/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" lockedadd/src/lib.rt' EXIT
    sed -i 's/expected,current)/expected,expected)/' lockedadd/src/lib.rt
    if cmp -s lockedadd/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //lockedadd:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //lockedadd:lockedadd failed' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    test "$(grep -c "^error:" "$work/result")" = 1
    echo "PASS proof rejects ignoring the lock readback"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //lockedadd:candidate //worktreelock:candidate //worktreelist:candidate //linkedattach:candidate //worktreeunlock:candidate //linkednew:candidate //newbranch:candidate //linkedhead:candidate //looseread:candidate
fi
helpers=(worktreelock/cli.py linkedattach/cli.py worktreeunlock/cli.py linkednew/cli.py newbranch/cli.py lockedadd/{test.py,check.sh,cli.py} linkedhead/cli.py looseread/read.py)
sha256sum build/rattle /git/git {loosepath,blob,directref,headref,currentbranch,linkedbranch,linkedstage,linkedhead,unframe,frames,looseread,linkednew,newbranch,worktreeunlock,linkedattach,worktreelist,worktreelock,lockedadd}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
cp --parents "${helpers[@]}" "$work/"
mkdir "$work/worktreelist"
for p in worktreelock worktreelist linkedattach worktreeunlock linkednew newbranch lockedadd linkedhead looseread; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS nine executables match their verdicts"
cd "$work/lockedadd"
python3 -Bu test.py
