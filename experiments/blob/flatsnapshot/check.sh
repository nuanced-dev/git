#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp flatsnapshot/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" flatsnapshot/src/lib.rt' EXIT
    sed -i 's/same(&text,hex)/true/' flatsnapshot/src/lib.rt
    if cmp -s flatsnapshot/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //flatsnapshot:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //flatsnapshot:flatsnapshot failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.exact' "$work/result"
    echo "PASS proof rejects ignoring a hex ID"
    exit
fi
bash /tmp/build.sh //flatsnapshot:candidate //diffcheck:candidate
sha256sum build/rattle /git/git {blob,showfile,loosepath,oidcodec,trees,rebuild,stagediff,revisiondiff,indexentry,indexheader,indexrecords,treediff,diffcheck,flatsnapshot}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} flatsnapshot/{test.py,check.sh}
for p in flatsnapshot diffcheck; do
    mkdir "$work/$p"
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS both tested executables match their verdicts"
cp flatsnapshot/test.py "$work/flatsnapshot/"
cd "$work/flatsnapshot"
python3 -u test.py
