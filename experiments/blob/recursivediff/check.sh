#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp recursivediff/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" recursivediff/src/lib.rt' EXIT
    sed -i 's/order(prev,p)/order(\&[],p)/' recursivediff/src/lib.rt
    if cmp -s recursivediff/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //recursivediff:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //recursivediff:recursivediff failed' "$work/result"
    grep -Fq 'specs.follows' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects ignoring the preceding batch"
    exit
fi
packages=(recursivediff recursivetree ancestorpath looseread)
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //recursivediff:candidate //recursivetree:candidate //ancestorpath:candidate //looseread:candidate
fi
helpers=(recursivetree/cli.py recursivediff/{cli.py,test.py,check.sh} ancestorpath/cli.py branchtip/tip.py directref/branch.py largeblob/cli.py treepath/cli.py looseread/read.py)
sha256sum build/rattle /git/git {recursivediff,diffcheck,treediff,revisiondiff,stagediff,indexentry,indexheader,indexrecords,blob,frames,unframe,loosepath,looseread,trees,oidcodec,listtree,recursivetree,ancestorpath,chaincheck,ancestor,rebuild,showfile,branchtip,directref,headref,readhead,commitlink,commits}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS four executables match their verdicts"
cd "$work/recursivediff"
python3 -Bu test.py
