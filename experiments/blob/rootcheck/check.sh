#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp rootcheck/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" rootcheck/src/lib.rt' EXIT
    sed -i 's/kind == 1 && //' rootcheck/src/lib.rt
    if cmp -s rootcheck/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //rootcheck:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //rootcheck:rootcheck failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    echo "PASS proof rejects ignoring the root type"
    exit
fi
bash /tmp/build.sh //rootcheck:candidate
sha256sum build/rattle /git/git {blob,loosepath,oidcodec,trees,treesnapshot,frames,unframe,looseread,subtreecheck,rebuild,showfile,treedirs,dircheck,rootcheck}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} looseread/read.py treedirs/dirs.py dircheck/dirs.py rootcheck/{test.py,dirs.py,check.sh}
p=rootcheck
mkdir "$work/$p"
sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
cp bazel-bin/"$p"/candidate "$work/$p/"
cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
echo "PASS tested executable matches its verdict"
mkdir "$work/dircheck"
cp dircheck/dirs.py "$work/dircheck/"
mkdir "$work/looseread" "$work/treedirs"
cp treedirs/dirs.py "$work/treedirs/"
cp looseread/read.py "$work/looseread/"
cp rootcheck/{test.py,dirs.py} "$work/rootcheck/"
cd "$work/rootcheck"
PYTHONPATH="$work" python3 -u test.py
