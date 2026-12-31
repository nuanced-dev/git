#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp worktreeunlock/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" worktreeunlock/src/lib.rt' EXIT
    sed -i 's/same(saved,current)/true/' worktreeunlock/src/lib.rt
    if cmp -s worktreeunlock/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //worktreeunlock:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //worktreeunlock:worktreeunlock failed' "$work/result"
    grep -Fq 'specs.bound' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    test "$(grep -c "^error:" "$work/result")" = 1
    echo "PASS proof rejects ignoring a changed marker"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //worktreeunlock:candidate //worktreelock:candidate //worktreelist:candidate //linkedattach:candidate //linkedcreate:candidate //linkedhead:candidate //looseread:candidate
fi
helpers=(worktreelock/cli.py linkedattach/cli.py linkedcreate/cli.py worktreeunlock/{test.py,check.sh,cli.py} linkedhead/cli.py looseread/read.py)
sha256sum build/rattle /git/git {loosepath,blob,directref,headref,currentbranch,linkedbranch,linkedstage,linkedhead,unframe,frames,looseread,linkedcreate,linkedattach,worktreelist,worktreelock,worktreeunlock}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
cp --parents "${helpers[@]}" "$work/"
mkdir "$work/worktreelist"
for p in worktreelock worktreelist linkedattach linkedcreate worktreeunlock linkedhead looseread; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS seven executables match their verdicts"
cd "$work/worktreeunlock"
python3 -Bu test.py
