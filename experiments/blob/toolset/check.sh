#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp toolset/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" toolset/src/lib.rt' EXIT
    sed -i 's/roster(xs)/true/' toolset/src/lib.rt
    if cmp -s toolset/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //toolset:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //toolset:toolset failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    echo "PASS proof rejects ignoring the ordered roster"
    exit
fi
packages=(checkoutall branchinstall treeindexwrite checkoutfile indexsnapshot looseread toolset)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
sha256sum build/rattle /git/git toolset/{check.sh,test.py} looseread/{read.py,test.py}
for p in $( { printf '%s\n' "${packages[@]}"; grep -hoE '"//[a-z]+"' "${packages[@]/%//BUILD.bazel}" | tr -d '"/'; } | sort -u); do
    sha256sum "$p"/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt}
done
for p in "${packages[@]}"; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/{candidate,candidate.verdict} "$work/$p/"
    cmp "$work/$p/candidate" "$work/$p/candidate.verdict"
done
echo "PASS seven tested executables match their verdicts"
fresh=$(mktemp -d /rt/rattle/reader_XXXXXXXX)
cp -r looseread/{src,proofs,specs,main.rs,BUILD.bazel} "$fresh/"
label=${fresh##*/}
bash /tmp/build.sh "//$label:candidate"
sha256sum bazel-bin/"$label"/{candidate,candidate.verdict,looseread.theorem}
cp bazel-bin/"$label"/candidate "$work/alternate"
cmp "$work/alternate" bazel-bin/"$label"/candidate.verdict
cp toolset/test.py "$work/toolset/"
cp looseread/{read.py,test.py} "$work/looseread/"
(cd "$work/toolset"; python3 -u test.py)
(cd "$work/looseread"; python3 -u test.py)
