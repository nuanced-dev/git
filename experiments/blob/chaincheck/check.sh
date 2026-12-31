#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp chaincheck/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" chaincheck/src/lib.rt' EXIT
    sed -i 's/same(body,payload)/true/' chaincheck/src/lib.rt
    if cmp -s chaincheck/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //chaincheck:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //chaincheck:chaincheck failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.complete' "$work/result"
    echo "PASS proof rejects ignoring the decoded body"
    exit
fi
packages=(ancestor chaincheck headref directref looseread commitlink)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
helpers=(looseread/read.py directref/branch.py headref/head.py chaincheck/{history.py,test.py})
sha256sum build/rattle /git/git {blob,showfile,rebuild,frames,unframe,loosepath,looseread,commits,commitlink,directref,headref,ancestor,chaincheck}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    "${helpers[@]}" chaincheck/check.sh
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    mkdir -p "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS ${#packages[@]} tested executables match their verdicts"
cd "$work/chaincheck"
python3 -u test.py
