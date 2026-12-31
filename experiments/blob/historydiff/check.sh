#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp historydiff/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" historydiff/src/lib.rt' EXIT
    sed -i 's/!same(\&chosen,\&line)/false/' historydiff/src/lib.rt
    if cmp -s historydiff/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //historydiff:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //historydiff:historydiff failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    echo "PASS proof rejects ignoring the selected ancestor"
    exit
fi
packages=(looseread directref headref commitlink historydiff)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
sha256sum build/rattle /git/git {blob,loosepath,oidcodec,trees,treesnapshot,frames,unframe,looseread,subtreecheck,rebuild,showfile,treedirs,dircheck,rootcheck,twolevel,indexentry,indexheader,indexrecords,stagediff,revisiondiff,treediff,diffcheck,leveldiff,commits,commitlink,readhead,commitdiff,directref,headref,ancestor,historydiff}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} looseread/read.py treedirs/dirs.py twolevel/files.py historydiff/{test.py,diff.py,check.sh}
for p in "${packages[@]}"; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS ${#packages[@]} tested executables match their verdicts"
sha256sum directref/branch.py headref/head.py
cp directref/branch.py "$work/directref/"
cp headref/head.py "$work/headref/"
mkdir "$work/twolevel"
cp twolevel/files.py "$work/twolevel/"
mkdir "$work/treedirs"
cp treedirs/dirs.py "$work/treedirs/"
cp looseread/read.py "$work/looseread/"
cp historydiff/{test.py,diff.py} "$work/historydiff/"
cd "$work/historydiff"
PYTHONPATH="$work" python3 -u test.py
