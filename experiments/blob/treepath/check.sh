#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp treepath/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" treepath/src/lib.rt' EXIT
    sed -i 's/true,\*dir/true,!*dir/' treepath/src/lib.rt
    if cmp -s treepath/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //treepath:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //treepath:treepath failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.exact' "$work/result"
    echo "PASS proof rejects flipping the directory flag"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //treepath:candidate //looseread:candidate
fi
sha256sum build/rattle /git/git {blob,frames,unframe,loosepath,looseread,trees,listtree,oidcodec,treepath}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} treepath/{check.sh,test.py,cli.py} looseread/read.py
for p in treepath looseread; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS both tested executables match their verdicts"
cp treepath/{cli.py,test.py} "$work/treepath/"
cp looseread/read.py "$work/looseread/"
cd "$work/treepath"
python3 -Bu test.py
