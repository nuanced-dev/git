#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkedstage/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkedstage/src/lib.rt' EXIT
    sed -i 's/same(common,.*)/true/' linkedstage/src/lib.rt
    if cmp -s linkedstage/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkedstage:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkedstage:linkedstage failed' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects ignoring commondir"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //linkedstage:candidate //bigstage:candidate
fi
sha256sum build/rattle /git/git {loosepath,blob,directref,headref,currentbranch,linkedbranch,linkedstage,bigstage,indexheader,indexentry,indexrecords,showfile,oidcodec}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} linkedstage/{cli.py,test.py,check.sh}
cp linkedstage/{cli.py,test.py} "$work/"
for p in linkedstage bigstage; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p"
    cmp "$work/$p" bazel-bin/"$p"/candidate.verdict
done
echo "PASS both executables match their verdicts"
cd "$work"
python3 -Bu test.py
