#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp workdiff/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" workdiff/src/lib.rt' EXIT
    sed -i 's/true,68/true,0/' workdiff/src/lib.rt
    if cmp -s workdiff/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //workdiff:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //workdiff:workdiff failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.status' "$work/result"
    echo "PASS proof rejects ignoring a missing file"
    exit
fi
packages=(workdiff indexlookup indexsnapshot looseread)
targets=()
for p in "${packages[@]}"; do targets+=("//$p:candidate"); done
bash /tmp/build.sh "${targets[@]}"
helpers=(indexfile/verify.py indexsnapshot/snapshot.py indexlookup/lookup.py looseread/read.py
    workdiff/{diff.py,test.py})
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexfile,indexsnapshot,frames,unframe,loosepath,looseread,indexencode,indexsequence,indexpaths,oidcodec,indexlookup,workdiff}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    "${helpers[@]}" workdiff/check.sh
cp --parents "${helpers[@]}" "$work/"
for p in "${packages[@]}"; do
    sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS four tested executables match their verdicts"
cd "$work/workdiff"
python3 -u test.py
