#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
for p in treepath looseread; do
    mkdir "$work/$p"
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
cp treepath/cli.py "$work/treepath/"
cp looseread/read.py "$work/looseread/"
cd "$work"
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
/git/git init -q --template= --object-format=sha1
/git/git unpack-objects -q
tree=411c67b884274da4d2c5e27aa34fe3b852918eab
path=blob/checkoutall/src/lib.rt
python=$(command -v python3)
candidate() {
    PATH=/nonexistent "$python" -B treepath/cli.py --git-dir .git "$@"
}
echo "tree=$tree"
echo "path=$path"
echo 'candidate rev-parse --verify "$tree:$path"'
candidate rev-parse --verify "$tree:$path" >id
cat id
/git/git rev-parse --verify "$tree:$path" | cmp - id
echo 'candidate cat-file blob "$tree:$path" >recovered.rt'
candidate cat-file blob "$tree:$path" >recovered.rt
head -6 recovered.rt
/git/git cat-file blob "$tree:$path" | cmp - recovered.rt
echo "PASS $(wc -c <recovered.rt) bytes match Git"
