#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkedrefshow/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkedrefshow/src/lib.rt' EXIT
    sed -i 's/same(tail,path)/true/' linkedrefshow/src/lib.rt
    if cmp -s linkedrefshow/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkedrefshow:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkedrefshow:linkedrefshow failed' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq "found 1 error" "$work/result"
    echo "PASS proof rejects ignoring the literal path"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //linkedrefshow:candidate //linkedreftree:candidate //treepath:candidate //wideblob:candidate //largeblob:candidate //pastbranch:candidate //linkedancestor:candidate //linkedattach:candidate //linkedhead:candidate //looseread:candidate
fi
helpers=(linkedreftree/cli.py treepath/cli.py wideblob/cli.py largeblob/cli.py pastbranch/cli.py linkedancestor/cli.py linkedattach/cli.py linkedrefshow/{test.py,check.sh,cli.py} linkedhead/cli.py looseread/read.py)
sha256sum build/rattle /git/git {linkedpath,linkedreftree,treepath,trees,listtree,oidcodec,largeblob,wideblob,linkedref,linkedtree,readhead,pastbranch,newbranch,linkedancestor,ancestor,commits,commitlink,rebuild,showfile,chaincheck,loosepath,blob,directref,headref,currentbranch,linkedbranch,linkedstage,linkedhead,unframe,frames,looseread,linkedrefshow,linkedattach}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
cp --parents "${helpers[@]}" "$work/"
for p in linkedrefshow linkedreftree treepath wideblob largeblob pastbranch linkedancestor linkedattach linkedhead looseread; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS ten executables match their verdicts"
cd "$work/linkedrefshow"
python3 -Bu test.py
