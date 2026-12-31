#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp revisiondiff/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" revisiondiff/src/lib.rt' EXIT
    sed -i 's/code,0/code,10/' revisiondiff/src/lib.rt
    if cmp -s revisiondiff/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //revisiondiff:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //revisiondiff:revisiondiff failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.row' "$work/result"
    echo "PASS proof rejects replacing the NUL delimiter with LF"
    exit
fi
packages=(revisiondiff ancestor looseread listtree commitlink directref headref)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
helpers=(ancestor/history.py looseread/read.py
    listtree/cli.py commitlink/resolve.py directref/branch.py headref/head.py revisiondiff/{diff.py,test.py})
sha256sum build/rattle /git/git {blob,showfile,frames,unframe,loosepath,looseread,oidcodec,trees,commits,commitlink,listtree,directref,headref,rebuild,ancestor,stagediff,revisiondiff}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    "${helpers[@]}" revisiondiff/check.sh
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS seven tested executables match their verdicts"
cd "$work/revisiondiff"
python3 -u test.py
