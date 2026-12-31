#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp branchtip/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" branchtip/src/lib.rt' EXIT
    sed -i 's/same(name,branch)/true/' branchtip/src/lib.rt
    if cmp -s branchtip/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //branchtip:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //branchtip:branchtip failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.matches' "$work/result"
    echo "PASS proof rejects ignoring the branch name"
    exit
fi
packages=(branchtip)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
helpers=(branchtip/test.py branchtip/tip.py directref/branch.py looseread/read.py)
sha256sum build/rattle /git/git {blob,loosepath,directref,headref,branchtip}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    "${helpers[@]}" branchtip/check.sh
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    mkdir -p "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS ${#packages[@]} tested executables match their verdicts"
cd "$work/branchtip"
python3 -u test.py
