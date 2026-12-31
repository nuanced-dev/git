#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp treeedge/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" treeedge/src/lib.rt' EXIT
    sed -i 's/ && same(id,oid)//' treeedge/src/lib.rt
    if cmp -s treeedge/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //treeedge:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //treeedge:treeedge failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.directory' "$work/result"
    echo "PASS proof rejects ignoring the parent entry ID"
    exit
fi
bash /tmp/build.sh //treeedge:candidate
sha256sum build/rattle /git/git {blob,loosepath,oidcodec,trees,treesnapshot,frames,unframe,looseread,subtreecheck,treeedge}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} looseread/read.py treeedge/{test.py,check.sh}
p=treeedge
mkdir "$work/$p"
sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
cp bazel-bin/"$p"/candidate "$work/$p/"
cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
echo "PASS tested executable matches its verdict"
cp looseread/read.py "$work/$p/"
cp treeedge/test.py "$work/treeedge/"
cd "$work/treeedge"
python3 -u test.py
