#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp indexremove/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" indexremove/src/lib.rt' EXIT
    sed -i "s/Ordering::Equal/Ordering::Less/" indexremove/src/lib.rt
    if cmp -s indexremove/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //indexremove:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //indexremove:indexremove failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.remove' "$work/result"
    echo "PASS proof rejects removing a smaller path instead of an equal path"
    exit
fi
bash /tmp/build.sh //indexinstall:candidate //indexsnapshot:candidate //indexwrite:candidate //indexremove:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexencode,indexsequence,indexpaths,indexwrite,indexfile,indexinstall,indexsnapshot,indexremove}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexinstall/{main.rs,install.py} indexsnapshot/{main.rs,snapshot.py} indexwrite/{main.rs,emit.py} indexupdate/update.py indexremove/{main.rs,remove.py,test.py,check.sh}
for package in indexremove indexinstall indexsnapshot indexwrite; do
    mkdir "$work/$package"
    sha256sum bazel-bin/"$package"/{candidate,candidate.verdict,"$package".theorem}
    cp bazel-bin/"$package"/candidate "$work/$package/"
    cmp "$work/$package/candidate" bazel-bin/"$package"/candidate.verdict
done
echo "PASS all four tested executables match their verdicts"
cp indexinstall/install.py "$work/indexinstall/"
cp indexsnapshot/snapshot.py "$work/indexsnapshot/"
cp indexwrite/emit.py "$work/indexwrite/"
mkdir "$work/indexupdate"
cp indexupdate/update.py "$work/indexupdate/"
cp indexremove/{remove.py,test.py} "$work/indexremove/"
cd "$work/indexremove"
python3 -u test.py
