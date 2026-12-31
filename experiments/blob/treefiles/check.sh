#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp treefiles/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" treefiles/src/lib.rt' EXIT
    sed -i 's/\[47\]/[46]/' treefiles/src/lib.rt
    if cmp -s treefiles/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //treefiles:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //treefiles:treefiles failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.joined' "$work/result"
    echo "PASS proof rejects replacing slash with dot"
    exit
fi
packages=(treefiles listtree looseread)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
helpers=(looseread/read.py listtree/cli.py treefiles/{cli.py,test.py})
sha256sum build/rattle /git/git {blob,showfile,frames,unframe,loosepath,looseread,trees,oidcodec,listtree,treefiles}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    "${helpers[@]}" treefiles/check.sh
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS three tested executables match their verdicts"
cd "$work/treefiles"
python3 -u test.py
