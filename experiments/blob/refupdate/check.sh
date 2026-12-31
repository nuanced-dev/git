#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp refupdate/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" refupdate/src/lib.rt' EXIT
    sed -i 's/same(id,expected)/same(id,id)/' refupdate/src/lib.rt
    if cmp -s refupdate/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //refupdate:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //refupdate:refupdate failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.allowed' "$work/result"
    echo "PASS proof rejects ignoring the old branch value"
    exit
fi
bash /tmp/build.sh //refupdate:candidate //directref:candidate //looseread:candidate
sha256sum build/rattle /git/git {blob,frames,unframe,loosepath,looseread,directref,refupdate}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    looseread/{main.rs,read.py} directref/{main.rs,branch.py} refupdate/{main.rs,update.py,test.py,check.sh}
for package in refupdate directref looseread; do
    mkdir "$work/$package"
    sha256sum bazel-bin/"$package"/{candidate,candidate.verdict,"$package".theorem}
    cp bazel-bin/"$package"/candidate "$work/$package/"
    cmp "$work/$package/candidate" bazel-bin/"$package"/candidate.verdict
done
echo "PASS three tested executables match their verdicts"
cp directref/branch.py "$work/directref/"
cp looseread/read.py "$work/looseread/"
cp refupdate/{test.py,update.py} "$work/refupdate/"
cd "$work/refupdate"
python3 -u test.py
