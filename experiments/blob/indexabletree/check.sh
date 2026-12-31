#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp indexabletree/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" indexabletree/src/lib.rt' EXIT
    sed -i 's/!rows.is_empty() && populated(rest)/populated(rest)/' indexabletree/src/lib.rt
    if cmp -s indexabletree/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //indexabletree:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //indexabletree:indexabletree failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.populated' "$work/result"
    echo "PASS proof rejects allowing empty child trees"
    exit
fi
bash /tmp/build.sh //indexabletree:candidate //twolevel:candidate
sha256sum build/rattle /git/git {blob,loosepath,oidcodec,trees,treesnapshot,frames,unframe,looseread,subtreecheck,rebuild,showfile,treedirs,dircheck,rootcheck,twolevel,indexabletree}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} looseread/read.py treedirs/dirs.py indexabletree/{test.py,files.py,check.sh}
for p in twolevel indexabletree; do
mkdir "$work/$p"
sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
cp bazel-bin/"$p"/candidate "$work/$p/"
cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS both tested executables match their verdicts"
mkdir "$work/looseread" "$work/treedirs"
cp treedirs/dirs.py "$work/treedirs/"
cp looseread/read.py "$work/looseread/"
cp indexabletree/{test.py,files.py} "$work/indexabletree/"
cd "$work/indexabletree"
PYTHONPATH="$work" python3 -u test.py
