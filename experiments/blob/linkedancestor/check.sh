#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkedancestor/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkedancestor/src/lib.rt' EXIT
    sed -i 's/same(id,tip)/true/' linkedancestor/src/lib.rt
    if cmp -s linkedancestor/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkedancestor:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkedancestor:linkedancestor failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    echo "PASS proof rejects ignoring the linked tip"
    exit
fi
packages=(linkedancestor linkedhead looseread)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
if [[ ${1:-} != tested ]]; then bash /tmp/build.sh "${targets[@]}"; fi
helpers=(looseread/read.py linkedhead/cli.py linkedancestor/{cli.py,test.py})
sha256sum build/rattle /git/git {blob,showfile,rebuild,frames,unframe,loosepath,looseread,commits,commitlink,directref,headref,ancestor,chaincheck,currentbranch,linkedbranch,linkedstage,linkedhead,linkedancestor}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    "${helpers[@]}" linkedancestor/check.sh
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    mkdir -p "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS ${#packages[@]} tested executables match their verdicts"
cd "$work/linkedancestor"
python3 -Bu test.py
