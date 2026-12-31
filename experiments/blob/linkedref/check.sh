#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkedref/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkedref/src/lib.rt' EXIT
    sed -i 's/!named(request,name)/false/' linkedref/src/lib.rt
    if cmp -s linkedref/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkedref:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkedref:linkedref failed' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq "found 1 error" "$work/result"
    echo "PASS proof rejects ignoring the requested ref path"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //linkedref:candidate //pastbranch:candidate //linkedancestor:candidate //linkedattach:candidate //linkedhead:candidate //looseread:candidate
fi
helpers=(pastbranch/cli.py linkedancestor/cli.py linkedattach/cli.py linkedref/{test.py,check.sh,cli.py} linkedhead/cli.py looseread/read.py)
sha256sum build/rattle /git/git {pastbranch,newbranch,linkedancestor,ancestor,commits,commitlink,rebuild,showfile,chaincheck,loosepath,blob,directref,headref,currentbranch,linkedbranch,linkedstage,linkedhead,unframe,frames,looseread,linkedref,linkedattach}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
cp --parents "${helpers[@]}" "$work/"
for p in linkedref pastbranch linkedancestor linkedattach linkedhead looseread; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS six executables match their verdicts"
cd "$work/linkedref"
python3 -Bu test.py
