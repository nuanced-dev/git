#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
if [[ ${1:-} == negative ]]; then
    cp parentedit/src/lib.rt "$work/lib.rt"
    trap 'cp "$work/lib.rt" parentedit/src/lib.rt' EXIT
    sed -i 's/q.is_empty()/true/' parentedit/src/lib.rt
    if cmp -s parentedit/src/lib.rt "$work/lib.rt"; then exit 1; fi
    if bash /tmp/build.sh //parentedit:candidate >"$work/result" 2>&1; then exit 1; fi
    cat "$work/result"
    grep -Fq 'Checking the theorem of //parentedit:parentedit failed' "$work/result"
    grep -Fq 'goal returns' "$work/result"
    grep -Fq 'specs.direct' "$work/result"
    echo "PASS proof rejects ignoring a second parent"
    exit
fi
bash /tmp/build.sh //parentedit:candidate //commitedit:candidate
sha256sum build/rattle /git/git {blob,loosepath,oidcodec,trees,treesnapshot,frames,unframe,looseread,subtreecheck,rebuild,showfile,treedirs,dircheck,rootcheck,twolevel,blobguard,manifestguard,treesources,commitlink,commits,readhead,commitsources,manifestdiff,addfile,indexentry,commitreview,byteedit,commitedit,parentedit}/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt} looseread/read.py treedirs/dirs.py twolevel/files.py treesources/files.py commitdiff/diff.py commitsources/files.py reviewbuild/{BUILD.bazel,src/lib.rt,specs/Lib.antt,proofs/*.antt,main.rs,test.py,check.sh} parentedit/{test.py,files.py,check.sh}
for p in commitedit parentedit; do
mkdir "$work/$p"
sha256sum "$p/main.rs" bazel-bin/"$p"/{candidate,candidate.verdict,"$p".theorem}
cp bazel-bin/"$p"/candidate "$work/$p/"
cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
echo "PASS both tested executables match their verdicts"
cp --parents commitsources/files.py reviewbuild/{BUILD.bazel,src/lib.rt,specs/Lib.antt,proofs/*.antt,main.rs,test.py,check.sh} "$work/"
mkdir "$work/treesources" "$work/commitdiff" "$work/twolevel"
cp treesources/files.py "$work/treesources/"
cp commitdiff/diff.py "$work/commitdiff/"
cp twolevel/files.py "$work/twolevel/"
mkdir "$work/looseread" "$work/treedirs"
cp treedirs/dirs.py "$work/treedirs/"
cp looseread/read.py "$work/looseread/"
cp parentedit/{test.py,files.py} "$work/parentedit/"
cd "$work/parentedit"
PYTHONPATH="$work" python3 -u test.py
