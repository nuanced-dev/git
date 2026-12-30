#!/bin/bash
set -euo pipefail
docker run -dit --name vgblob --platform linux/amd64 --cpus 3 --memory 16g rust@sha256:348bbd81d9ca743b08e1093f830fb4c0460cedbf34e99689bb8f68872a33efd8 bash
docker cp build.sh vgblob:/tmp/build.sh
docker exec vgblob bash -ec '
mkdir /rt
curl -fLsS --retry 3 https://codeload.github.com/anthropics/rattle/tar.gz/3237c1496bb7566637d2bacf51c67d8c984d4e56 -o /tmp/src.tgz
echo "4e5d430bc3da0ac290af65d97899923e08cb2941e95258d198666c8b752446f0  /tmp/src.tgz" | sha256sum -c -
tar xzf /tmp/src.tgz --strip-components=1 -C /rt
cd /rt/rattle
mkdir -p build blob
curl -fLsS --retry 3 https://github.com/aarondcarr/rattle-automata/releases/download/build-3237c1496/rattle-3237c1496-x86_64-linux.tar.gz -o /tmp/compiler.gz
tar xzf /tmp/compiler.gz -O rattle > build/rattle
echo "f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0  build/rattle" | sha256sum -c -
chmod +x build/rattle
bash /tmp/build.sh //library/std'
