#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp linkedcheckout/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" linkedcheckout/src/lib.rt' EXIT
    sed -i 's/linkedshow::selected(p,h,row)/true/' linkedcheckout/src/lib.rt
    if cmp -s linkedcheckout/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //linkedcheckout:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //linkedcheckout:linkedcheckout failed' "$work/result"
    grep -Fq 'specs.valid' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects ignoring the staged row"
    exit
fi
if [[ ${1:-} != tested ]]; then
    bash /tmp/build.sh //linkedcheckout:candidate //linkedstage:candidate //bigstage:candidate //largeblob:candidate //looseread:candidate
fi
helpers=(linkedstage/cli.py largeblob/cli.py treepath/cli.py looseread/read.py linkedcheckout/{cli.py,test.py,check.sh})
sha256sum build/rattle /git/git {loosepath,blob,directref,headref,currentbranch,linkedbranch,linkedstage,bigstage,indexheader,indexentry,indexrecords,showfile,oidcodec,frames,unframe,looseread,largeblob,linkedshow,addfile,largecheckout,dircheckout,linkedcheckout}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} "${helpers[@]}"
cp --parents "${helpers[@]}" "$work/"
for p in linkedstage bigstage largeblob looseread linkedcheckout; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    dest="$work/$p/candidate"
    case "$p" in linkedstage|bigstage) dest="$work/linkedstage/$p";; esac
    cp bazel-bin/"$p"/candidate "$dest"
    cmp "$dest" bazel-bin/"$p"/candidate.verdict
done
echo "PASS five executables match their verdicts"
cd "$work/linkedcheckout"
python3 -Bu test.py
