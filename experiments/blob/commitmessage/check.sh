#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp commitmessage/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" commitmessage/src/lib.rt' EXIT
    sed -i 's/same(m,msg)/true/' commitmessage/src/lib.rt
    if cmp -s commitmessage/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //commitmessage:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //commitmessage:commitmessage failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.direct' "$work/result"
    echo "PASS proof rejects ignoring the commit message"
    exit
fi
packages=(commitmessage)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
helpers=(commitmessage/test.py)
sha256sum build/rattle /git/git {blob,loosepath,commits,frames,unframe,looseread,commitmessage}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    "${helpers[@]}" commitmessage/check.sh
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    mkdir -p "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS ${#packages[@]} tested executables match their verdicts"
cd "$work/commitmessage"
python3 -u test.py
