#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp treesnapshot/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" treesnapshot/src/lib.rt' EXIT
    sed -i 's/if [*]dir != [*]flag || /if /' treesnapshot/src/lib.rt
    if cmp -s treesnapshot/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //treesnapshot:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //treesnapshot:treesnapshot failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.exact' "$work/result"
    echo "PASS proof rejects ignoring directory flags"
    exit
fi
bash /tmp/build.sh //treesnapshot:candidate
sha256sum build/rattle /git/git {blob,loosepath,oidcodec,trees,treesnapshot}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} treesnapshot/{test.py,check.sh}
p=treesnapshot
mkdir "$work/$p"
sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
cp bazel-bin/"$p"/candidate "$work/$p/"
cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
echo "PASS tested executable matches its verdict"
cp treesnapshot/test.py "$work/treesnapshot/"
cd "$work/treesnapshot"
python3 -u test.py
