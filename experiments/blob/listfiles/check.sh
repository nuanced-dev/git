#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp listfiles/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" listfiles/src/lib.rt' EXIT
    sed -i 's/\[0\]/[10]/' listfiles/src/lib.rt
    if cmp -s listfiles/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //listfiles:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //listfiles:listfiles failed' "$work/result"
    grep -Fq 'specs.paths' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    echo "PASS proof rejects LF instead of NUL"
    exit
fi
bash /tmp/build.sh //listfiles:candidate
sha256sum build/rattle /git/git {blob,showfile,indexentry,indexheader,indexrecords,indexfile,listfiles}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} \
    indexfile/verify.py listfiles/{main.rs,cli.py,test.py,check.sh} bazel-bin/listfiles/{candidate,candidate.verdict,listfiles.theorem}
mkdir "$work/listfiles" "$work/indexfile"
cp indexfile/verify.py "$work/indexfile/"
work="$work/listfiles"
cp bazel-bin/listfiles/candidate listfiles/{cli.py,test.py} "$work/"
cmp "$work/candidate" bazel-bin/listfiles/candidate.verdict
echo "PASS tested executable matches its verdict"
cd "$work"
python3 -u test.py
