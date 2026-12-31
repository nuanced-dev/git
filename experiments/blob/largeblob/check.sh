#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp largeblob/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" largeblob/src/lib.rt' EXIT
    sed -i 's/ && same(digest,id)//' largeblob/src/lib.rt
    if cmp -s largeblob/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //largeblob:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //largeblob:largeblob failed' "$work/result"
    grep -Fq 'specs.matches' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects omitting digest equality"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //largeblob:candidate //treepath:candidate //looseread:candidate
fi
sha256sum build/rattle /git/git {blob,frames,unframe,loosepath,looseread,trees,listtree,oidcodec,treepath,largeblob}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} largeblob/{check.sh,test.py,cli.py} treepath/cli.py looseread/read.py
for p in treepath looseread largeblob; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS all three tested executables match their verdicts"
cp treepath/cli.py "$work/treepath/"
cp looseread/read.py "$work/looseread/"
cp largeblob/{cli.py,test.py} "$work/largeblob/"
cd "$work/largeblob"
python3 -Bu test.py
