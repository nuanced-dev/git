#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkednew/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkednew/src/lib.rt' EXIT
    sed -i 's/linkedattach::check(file,back,admin,marker,common,sibling,dest,proposed)/true/' linkednew/src/lib.rt
    if cmp -s linkednew/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkednew:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkednew:linkednew failed' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq "found 1 error" "$work/result"
    echo "PASS proof rejects ignoring the sibling metadata"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //linkednew:candidate //newbranch:candidate //linkedattach:candidate //linkedhead:candidate //looseread:candidate
fi
helpers=(newbranch/cli.py linkedattach/cli.py linkednew/{test.py,check.sh,cli.py} linkedhead/cli.py looseread/read.py)
sha256sum build/rattle /git/git {loosepath,blob,directref,headref,currentbranch,linkedbranch,linkedstage,linkedhead,unframe,frames,looseread,linkednew,newbranch,linkedattach}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
cp --parents "${helpers[@]}" "$work/"
for p in linkednew newbranch linkedattach linkedhead looseread; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS five executables match their verdicts"
cd "$work/linkednew"
python3 -Bu test.py
