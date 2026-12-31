#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp treedirs/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" treedirs/src/lib.rt' EXIT
    sed -i 's/ && same(id,oid)//' treedirs/src/lib.rt
    if cmp -s treedirs/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //treedirs:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //treedirs:treedirs failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.directories' "$work/result"
    echo "PASS proof rejects ignoring the directory ID"
    exit
fi
bash /tmp/build.sh //treedirs:candidate //treeedge:candidate //subtreecheck:candidate
sha256sum build/rattle /git/git {blob,loosepath,oidcodec,trees,treesnapshot,frames,unframe,looseread,subtreecheck,treeedge,rebuild,showfile,treedirs}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} looseread/read.py treedirs/{test.py,dirs.py,check.sh}
for p in treeedge subtreecheck treedirs; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS all three executables match their verdicts"
mkdir "$work/looseread"
cp looseread/read.py "$work/looseread/"
cp treedirs/{test.py,dirs.py} "$work/treedirs/"
cd "$work/treedirs"
PYTHONPATH="$work" python3 -u test.py
