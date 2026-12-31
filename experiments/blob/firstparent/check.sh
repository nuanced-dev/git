#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp firstparent/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" firstparent/src/lib.rt' EXIT
    sed -i 's/Fields(_,p,_,/Fields(_,_,p,/' firstparent/src/lib.rt
    if cmp -s firstparent/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //firstparent:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //firstparent:firstparent failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.chain' "$work/result"
    echo "PASS proof rejects walking the second parent"
    exit
fi
packages=(firstparent headref directref looseread commitlink)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
helpers=(looseread/read.py directref/branch.py headref/head.py firstparent/{history.py,test.py})
sha256sum build/rattle /git/git {blob,showfile,rebuild,frames,unframe,loosepath,looseread,commits,commitlink,directref,headref,firstparent}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    "${helpers[@]}" firstparent/check.sh
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    mkdir -p "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS ${#packages[@]} tested executables match their verdicts"
cd "$work/firstparent"
python3 -u test.py
