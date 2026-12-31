#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp indexinstall/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" indexinstall/src/lib.rt' EXIT
    sed -i 's/ || !same(before,current)//' indexinstall/src/lib.rt
    if cmp -s indexinstall/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //indexinstall:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //indexinstall:indexinstall failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.allowed' "$work/result"
    echo "PASS proof rejects skipping the old byte comparison"
    exit
fi
bash /tmp/build.sh //indexwrite:candidate //indexinstall:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexencode,indexsequence,indexpaths,indexwrite,indexfile,indexinstall}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexwrite/{main.rs,emit.py} indexinstall/{main.rs,install.py,test.py,check.sh}
for package in indexinstall indexwrite; do
    mkdir "$work/$package"
    sha256sum bazel-bin/"$package"/{candidate,candidate.verdict,"$package".theorem}
    cp bazel-bin/"$package"/candidate "$work/$package/"
    cmp "$work/$package/candidate" bazel-bin/"$package"/candidate.verdict
done
echo "PASS both tested executables match their verdicts"
cp indexwrite/emit.py "$work/indexwrite/"
cp indexinstall/{install.py,test.py} "$work/indexinstall/"
cd "$work/indexinstall"
python3 -u test.py
