#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkedrefdiff/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkedrefdiff/src/lib.rt' EXIT
    sed -i 's/!same(other,right)/false/' linkedrefdiff/src/lib.rt
    if cmp -s linkedrefdiff/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkedrefdiff:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkedrefdiff:linkedrefdiff failed' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq "found 1 error" "$work/result"
    echo "PASS proof rejects ignoring the second traversal root"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //linkedrefdiff:candidate //linkedreftree:candidate //recursivetree:candidate //pastbranch:candidate //linkedancestor:candidate //linkedattach:candidate //linkedhead:candidate //looseread:candidate
fi
helpers=(linkedreftree/cli.py recursivediff/cli.py recursivetree/cli.py ancestorpath/cli.py branchtip/tip.py directref/branch.py largeblob/cli.py treepath/cli.py pastbranch/cli.py linkedancestor/cli.py linkedattach/cli.py linkedrefdiff/{test.py,check.sh,cli.py} linkedhead/cli.py looseread/read.py)
sha256sum build/rattle /git/git {linkedreftree,recursivediff,diffcheck,treediff,revisiondiff,stagediff,indexentry,indexheader,indexrecords,trees,oidcodec,listtree,recursivetree,linkedref,linkedtree,readhead,pastbranch,newbranch,linkedancestor,ancestor,commits,commitlink,rebuild,showfile,chaincheck,loosepath,blob,directref,headref,currentbranch,linkedbranch,linkedstage,linkedhead,unframe,frames,looseread,linkedrefdiff,linkedattach}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
cp --parents "${helpers[@]}" "$work/"
for p in linkedrefdiff linkedreftree recursivetree pastbranch linkedancestor linkedattach linkedhead looseread; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS eight executables match their verdicts"
cd "$work/linkedrefdiff"
python3 -Bu test.py
