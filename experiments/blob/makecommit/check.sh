#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp makecommit/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" makecommit/src/lib.rt' EXIT
    sed -i 's/lf.copy_from_slice(b"\\n")/lf.copy_from_slice(b"\\r")/' makecommit/src/lib.rt
    if cmp -s makecommit/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //makecommit:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //makecommit:makecommit failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.complete' "$work/result"
    echo "PASS proof rejects appending CR instead of LF"
    exit
fi
bash /tmp/build.sh //makecommit:candidate //commitwrite:candidate //looseread:candidate
sha256sum build/rattle /git/git {blob,frames,unframe,loosepath,looseread,commits,commitwrite,makecommit}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    looseread/{main.rs,read.py} loosewrite/write.py commitwrite/main.rs makecommit/{main.rs,create.py,test.py,check.sh}
for package in makecommit commitwrite looseread; do
    mkdir "$work/$package"
    sha256sum bazel-bin/"$package"/{candidate,candidate.verdict,"$package".theorem}
    cp bazel-bin/"$package"/candidate "$work/$package/"
    cmp "$work/$package/candidate" bazel-bin/"$package"/candidate.verdict
done
echo "PASS three tested executables match their verdicts"
cp loosewrite/write.py "$work/commitwrite/"
cp looseread/read.py "$work/looseread/"
cp makecommit/{test.py,create.py} "$work/makecommit/"
cd "$work/makecommit"
python3 -u test.py
