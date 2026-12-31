#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp commitdiff/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" commitdiff/src/lib.rt' EXIT
    sed -i 's/right,bp/left,bp/' commitdiff/src/lib.rt
    if cmp -s commitdiff/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //commitdiff:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //commitdiff:commitdiff failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    echo "PASS proof rejects reusing the first commit tree"
    exit
fi
bash /tmp/build.sh //commitdiff:candidate
sha256sum build/rattle /git/git {blob,loosepath,oidcodec,trees,treesnapshot,frames,unframe,looseread,subtreecheck,rebuild,showfile,treedirs,dircheck,rootcheck,twolevel,indexentry,indexheader,indexrecords,stagediff,revisiondiff,treediff,diffcheck,leveldiff,commits,commitlink,readhead,commitdiff}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} looseread/read.py treedirs/dirs.py twolevel/files.py commitdiff/{test.py,diff.py,check.sh}
p=commitdiff
mkdir "$work/$p"
sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
cp bazel-bin/"$p"/candidate "$work/$p/"
cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
echo "PASS tested executable matches its verdict"
mkdir "$work/twolevel"
cp twolevel/files.py "$work/twolevel/"
mkdir "$work/looseread" "$work/treedirs"
cp treedirs/dirs.py "$work/treedirs/"
cp looseread/read.py "$work/looseread/"
cp commitdiff/{test.py,diff.py} "$work/commitdiff/"
cd "$work/commitdiff"
PYTHONPATH="$work" python3 -u test.py
