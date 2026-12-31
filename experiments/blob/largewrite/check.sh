#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp largewrite/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" largewrite/src/lib.rt' EXIT
    sed -i 's/digit(n\/10000)/digit(n\/1000)/' largewrite/src/lib.rt
    if cmp -s largewrite/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //largewrite:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //largewrite:largewrite failed' "$work/result"
    grep -Fq 'specs.five' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects wrong ten-thousands digit"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //largewrite:candidate //largeblob:candidate //treepath:candidate //looseread:candidate
fi
sha256sum build/rattle /git/git {blob,frames,unframe,loosepath,looseread,trees,listtree,oidcodec,treepath,largeblob,largewrite}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} largewrite/{check.sh,test.py,cli.py} largeblob/cli.py treepath/cli.py loosewrite/write.py looseread/read.py
for p in treepath looseread largeblob largewrite; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS all four tested executables match their verdicts"
mkdir "$work/loosewrite"
cp loosewrite/write.py "$work/loosewrite/"
cp largeblob/cli.py "$work/largeblob/"
cp treepath/cli.py "$work/treepath/"
cp looseread/read.py "$work/looseread/"
cp largewrite/{cli.py,test.py} "$work/largewrite/"
cd "$work/largewrite"
python3 -Bu test.py
