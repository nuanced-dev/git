#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp indexsnapshot/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" indexsnapshot/src/lib.rt' EXIT
    sed -i 's@(n/256) as u8,(n%256) as u8@(n%256) as u8,(n/256) as u8@' indexsnapshot/src/lib.rt
    if cmp -s indexsnapshot/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //indexsnapshot:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //indexsnapshot:indexsnapshot failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.row' "$work/result"
    echo "PASS proof rejects reversing the path length bytes"
    exit
fi
bash /tmp/build.sh //indexwrite:candidate //indexsnapshot:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexencode,indexsequence,indexpaths,indexwrite,indexfile,indexsnapshot}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexwrite/{main.rs,emit.py} indexsnapshot/{main.rs,snapshot.py,test.py,check.sh}
for package in indexsnapshot indexwrite; do
    mkdir "$work/$package"
    sha256sum bazel-bin/"$package"/{candidate,candidate.verdict,"$package".theorem}
    cp bazel-bin/"$package"/candidate "$work/$package/"
    cmp "$work/$package/candidate" bazel-bin/"$package"/candidate.verdict
done
echo "PASS both tested executables match their verdicts"
cp indexwrite/emit.py "$work/indexwrite/"
cp indexsnapshot/{snapshot.py,test.py} "$work/indexsnapshot/"
cd "$work/indexsnapshot"
python3 -u test.py
