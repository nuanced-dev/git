# M153 · Rebuild the staged decoder and read its own trees

The [rehearsal](../../decoderbuild/test.py) restores an earlier decoder into the index, exports the complete package, then builds its reader and writer together under a fresh Bazel label. The [24-second recap](demo.mp4) presents the [recorded run](checked.log) at edited timing.

## Inputs and operation

Pinned Git prepares three disposable commits from the public trees package at `cf39e2b2df82a5c4e0d4a7eb9f9d22955f67681a`. The middle commit adds a comment. The tip restores the original. A separate working edit remains in place. With Git removed from PATH the adapters run the equivalents of these commands.

```bash
git --literal-pathspecs restore --source=HEAD~1 --staged -- src/lib.rt
git checkout-index --prefix=out/ --all
```

Git independently exports the same index and supplies the staged file list and bodies. The candidate export supplies the actual build directory. All 14 files and 46,250 bytes matched. The test requires tree `673001248c2248a56bb1b554656f7a1b5f3aa660` before building. The staged decoder has 11,283 bytes, HEAD has 11,268 and the working edit has 17.

## Proof and trust

The [kernel](../../decoderbuild/src/lib.rt) accepts exactly the [specified relation](../../decoderbuild/specs/Lib.antt). M152 checks the ordered prefixed export. The new check requires the observed build files to equal the same source list, including order, paths and complete contents. A one-byte change, missing build file and incomplete export were refused. Replacing a body comparison with self-comparison [failed verification](negative.log).

The host supplies the lists, invokes the tools and checks the package before and after compilation. These observations assume a stable workspace. They cannot detect transient changes or prove which bytes the compiler consumed. Trust includes the pinned source and fixture, Git’s staging oracle, list collection, packet handling, SHA-1, zlib, filesystem, build dependencies, compiler, proof checker and verdict provenance. The [role regressions](../../fixedroles/test.py) remain separate.

This exercises one real package in the bounded loose SHA-1 profile. Git still supplies the initial history, unpacking, independent checks and tree objects. Managing a complete packed repository and building the toolchain from recovered sources remain open.

## Checks

[Upstream Git](upstream.log) at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed 74 cases with two filesystem and four expensive-test skips. These suites exercise the reference. Direct comparisons use the recovered executables.

All 16 supporting executables matched their verdicts. The fresh reader and writer also matched their own verdicts byte for byte. All 250 source hashes matched the workspace, including 242 inputs checked against the public parent. The copied package matched the staged sources before and after compilation and again in the suite directory before the binaries were added.

For the root and three subtrees of the staged package, the rebuilt reader returned the records expected from Git’s NUL-delimited listing. The rebuilt writer reproduced all four original tree bodies (466, 79, 36 and 34 bytes). Both recovered suites passed, including 132 ordered pairs, 1,728 triples, 55 Git tree round trips and 90 refusals with empty output.

## Replay

Use a disposable container prepared with [setup.sh](../../setup.sh) and [reference.sh](../../reference.sh). Run from the repository root with BOX set to the container name. The pack includes the selected subtree and its descendants only. On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
tree=$(git rev-parse cf39e2b2df82a5c4e0d4a7eb9f9d22955f67681a:experiments)
test "$tree" = 411c67b884274da4d2c5e27aa34fe3b852918eab
pack=$(mktemp)
echo "$tree" | git pack-objects --stdout --revs >"$pack"
cd experiments/blob
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$BOX" tar xf -
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread trees listtree oidcodec treepath largeblob loosewrite largewrite \
  showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite \
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall largeexport decoderbuild |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/decoderbuild/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/decoderbuild/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2005-*sh t2006-*sh t2070-*sh t1010-*sh t1007-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
