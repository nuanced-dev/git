#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp twolevel/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" twolevel/src/lib.rt' EXIT
    sed -i 's/same(id,o) && leaves/leaves/' twolevel/src/lib.rt
    if cmp -s twolevel/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //twolevel:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //twolevel:twolevel failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.leaves' "$work/result"
    echo "PASS proof rejects skipping child file ID equality"
    exit
fi
bash /tmp/build.sh //twolevel:candidate
sha256sum build/rattle /git/git {blob,loosepath,oidcodec,trees,treesnapshot,frames,unframe,looseread,subtreecheck,rebuild,showfile,treedirs,dircheck,rootcheck,twolevel}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} looseread/read.py treedirs/dirs.py twolevel/{test.py,files.py,check.sh}
p=twolevel
mkdir "$work/$p"
sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
cp bazel-bin/"$p"/candidate "$work/$p/"
cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
echo "PASS tested executable matches its verdict"
mkdir "$work/looseread" "$work/treedirs"
cp treedirs/dirs.py "$work/treedirs/"
cp looseread/read.py "$work/looseread/"
cp twolevel/{test.py,files.py} "$work/twolevel/"
cd "$work/twolevel"
PYTHONPATH="$work" python3 -u test.py
