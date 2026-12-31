#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp wideblob/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" wideblob/src/lib.rt' EXIT
    sed -i 's/digit(n\/1000000)/digit(n\/100000)/' wideblob/src/lib.rt
    if cmp -s wideblob/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //wideblob:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //wideblob:wideblob failed' "$work/result"
    grep -Fq 'specs.valid7' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    test "$(grep -c "^error:" "$work/result")" = 1
    echo "PASS proof rejects repeating the second length digit"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //wideblob:candidate //largeblob:candidate //treepath:candidate //looseread:candidate
fi
sha256sum build/rattle /git/git {blob,frames,unframe,loosepath,looseread,trees,listtree,oidcodec,treepath,largeblob,wideblob}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} wideblob/{check.sh,test.py,cli.py} treepath/cli.py looseread/read.py
for p in treepath looseread largeblob wideblob; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS all four tested executables match their verdicts"
cp treepath/cli.py "$work/treepath/"
cp looseread/read.py "$work/looseread/"
cp wideblob/{cli.py,test.py} "$work/wideblob/"
cd "$work/wideblob"
python3 -Bu test.py
