#!/usr/bin/env bash
set -euo pipefail
cd /rt/rattle
work=$(mktemp -d)
for p in treepath looseread largeblob largewrite; do
    mkdir "$work/$p"
    cp bazel-bin/"$p"/candidate "$work/$p/"
    cmp "$work/$p/candidate" bazel-bin/"$p"/candidate.verdict
done
cp treepath/cli.py "$work/treepath/"
cp looseread/read.py "$work/looseread/"
cp largeblob/cli.py "$work/largeblob/"
mkdir "$work/loosewrite"
cp loosewrite/write.py "$work/loosewrite/"
cp largewrite/cli.py "$work/largewrite/"
cd "$work"
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
/git/git init -q --template= --object-format=sha1
/git/git unpack-objects -q
tree=411c67b884274da4d2c5e27aa34fe3b852918eab
path=blob/trees/src/lib.rt
python=$(command -v python3)
candidate() {
    local program=treepath
    if [[ $1 == cat-file ]]; then program=largeblob; fi
    PATH=/nonexistent "$python" -B "$program/cli.py" --git-dir .git "$@"
}
echo "path=$path"
candidate cat-file blob "$tree:$path" >edited.rt
echo "Original $(wc -c <edited.rt) bytes"
echo "Append a local comment"
printf '\n// local edit\n' >>edited.rt
echo "Edited $(wc -c <edited.rt) bytes"
/git/git init -q --template= --object-format=sha1 dest
echo 'candidate --git-dir dest/.git hash-object -w --stdin <edited.rt'
PATH=/nonexistent "$python" -B largewrite/cli.py --git-dir dest/.git hash-object -w --stdin <edited.rt >id
cat id
/git/git hash-object --stdin <edited.rt | cmp - id
echo "PASS Git printed the same ID"
/git/git -C dest cat-file blob "$(cat id)" | cmp - edited.rt
echo "PASS Git read back every edited byte"
test ! -e dest/.git/index
