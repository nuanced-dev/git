#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp indexupdate/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" indexupdate/src/lib.rt' EXIT
    sed -i '/if order == std::cmp::Ordering::Equal {/,/^            }/s/tail/xs/g' indexupdate/src/lib.rt
    if cmp -s indexupdate/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //indexupdate:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //indexupdate:indexupdate failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.put' "$work/result"
    echo "PASS proof rejects keeping the old entry after replacement"
    exit
fi
bash /tmp/build.sh //indexinstall:candidate //indexsnapshot:candidate //indexwrite:candidate //indexupdate:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexencode,indexsequence,indexpaths,indexwrite,indexfile,indexinstall,indexsnapshot,indexupdate}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexinstall/{main.rs,install.py} indexsnapshot/{main.rs,snapshot.py} indexwrite/{main.rs,emit.py} indexupdate/{main.rs,update.py,test.py,check.sh}
for package in indexupdate indexinstall indexsnapshot indexwrite; do
    mkdir "$work/$package"
    sha256sum bazel-bin/"$package"/{candidate,candidate.verdict,"$package".theorem}
    cp bazel-bin/"$package"/candidate "$work/$package/"
    cmp "$work/$package/candidate" bazel-bin/"$package"/candidate.verdict
done
echo "PASS all four tested executables match their verdicts"
cp indexinstall/install.py "$work/indexinstall/"
cp indexsnapshot/snapshot.py "$work/indexsnapshot/"
cp indexwrite/emit.py "$work/indexwrite/"
cp indexupdate/{update.py,test.py} "$work/indexupdate/"
cd "$work/indexupdate"
python3 -u test.py
