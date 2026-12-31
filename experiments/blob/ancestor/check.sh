#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp ancestor/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" ancestor/src/lib.rt' EXIT
    sed -i 's/Fields(_,p,_,/Fields(_,_,p,/' ancestor/src/lib.rt
    if cmp -s ancestor/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //ancestor:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //ancestor:ancestor failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.prefix' "$work/result"
    echo "PASS proof rejects walking the second parent"
    exit
fi
packages=(ancestor headref directref looseread commitlink)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
helpers=(looseread/read.py directref/branch.py headref/head.py ancestor/{history.py,test.py})
sha256sum build/rattle /git/git {blob,showfile,rebuild,frames,unframe,loosepath,looseread,commits,commitlink,directref,headref,ancestor}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    "${helpers[@]}" ancestor/check.sh
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    mkdir -p "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS ${#packages[@]} tested executables match their verdicts"
cd "$work/ancestor"
python3 -u test.py
