set -euo pipefail
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs | docker exec -i vgblob tar xf - -C /rt/rattle/blob
docker exec vgblob bash /tmp/build.sh
docker exec -w /rt/rattle vgblob bash -ec '
mkdir -p /tmp/b1
cmp bazel-bin/blob/candidate{,.verdict}
cp bazel-bin/blob/candidate /tmp/b1/candidate.new
mv /tmp/b1/candidate.new /tmp/b1/candidate
sha256sum build/rattle blob/{BUILD.bazel,src/lib.rt,specs/*.antt,proofs/*.antt,main.rs} bazel-bin/blob/{blob.theorem,candidate.verdict} /tmp/b1/candidate'
