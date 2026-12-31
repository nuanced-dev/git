#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp dircheck/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" dircheck/src/lib.rt' EXIT
    sed -i 's/same(p,q) && //' dircheck/src/lib.rt
    if cmp -s dircheck/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //dircheck:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //dircheck:dircheck failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.complete' "$work/result"
    echo "PASS proof rejects ignoring the directory name"
    exit
fi
bash /tmp/build.sh //dircheck:candidate //subtreecheck:candidate
sha256sum build/rattle /git/git {blob,loosepath,oidcodec,trees,treesnapshot,frames,unframe,looseread,subtreecheck,rebuild,showfile,treedirs,dircheck}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} looseread/read.py treedirs/dirs.py dircheck/{test.py,dirs.py,check.sh}
for p in subtreecheck dircheck; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS both executables match their verdicts"
mkdir "$work/looseread" "$work/treedirs"
cp treedirs/dirs.py "$work/treedirs/"
cp looseread/read.py "$work/looseread/"
cp dircheck/{test.py,dirs.py} "$work/dircheck/"
cd "$work/dircheck"
PYTHONPATH="$work" python3 -u test.py
