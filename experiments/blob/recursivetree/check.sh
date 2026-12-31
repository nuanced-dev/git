#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp recursivetree/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" recursivetree/src/lib.rt' EXIT
    sed -i 's/\[9\]/[32]/' recursivetree/src/lib.rt
    if cmp -s recursivetree/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //recursivetree:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //recursivetree:recursivetree failed' "$work/result"
    grep -Fq 'specs.row' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects replacing TAB with a space"
    exit
fi
packages=(recursivetree ancestorpath looseread)
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //recursivetree:candidate //ancestorpath:candidate //looseread:candidate
fi
helpers=(recursivetree/{cli.py,test.py,check.sh} ancestorpath/cli.py branchtip/tip.py directref/branch.py largeblob/cli.py treepath/cli.py looseread/read.py)
sha256sum build/rattle /git/git {blob,frames,unframe,loosepath,looseread,trees,oidcodec,listtree,recursivetree,ancestorpath,chaincheck,ancestor,rebuild,showfile,branchtip,directref,headref,readhead,commitlink,commits}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS three executables match their verdicts"
cd "$work/recursivetree"
python3 -Bu test.py
