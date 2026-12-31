# M98 · Check source bytes against a two-level tree

A substitute blob can be internally consistent and still be wrong for a particular path. This [checker](../../treesources/src/lib.rt) uses the same ordered path and ID list for the [tree projection](../twolevel/README.md) and the [source manifest](../manifestguard/README.md).

## Proof and trust

The total checker accepts exactly when both halves of the [specification](../../treesources/specs/Lib.antt) hold. The root and immediate tree frames must account for the complete file list in order. Each source path must match that list and each supplied blob frame must encode exactly the proposed contents for its ID. The caller supplies the root ID and scratch space meeting the stated capacities.

The scope is 1 to 128 regular files at the root or one directory below it. The loose SHA-1 object profile limits each body to 9,999 bytes. The host still chooses the root, inflates the frames, computes their digests and handles packets and output. The proof relies on those digests, the specifications and the toolchain. It does not establish which commit names the tree. The [reader](../../treesources/files.py) emits length-prefixed path and content pairs after the complete check.

## Evidence

The [build](build.log) passed. Removing the source check [failed the theorem](negative.log). The [checked run](checked.log) compared the tested executable with its full verdict byte for byte. All 93 source hashes matched, including 84 dependencies from the public parent.

The [fixture](../../treesources/test.py) compared seven snapshots with recursive ls-tree and cat-file from Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` in a disposable repository. It covered shared subtrees, raw names, a 511-byte path, empty and 9,999-byte blobs and 128 files. Empty snapshots, 129 paths and a third level were refused.

The [24-second demo](demo.mp4) shows the replacement blob and repeated hidden edit tests. Four list changes and twelve path, body, frame or digest faults also failed. Losing the final blob or corrupting the final subtree produced no partial output.

Both [upstream suites](upstream.log) exited successfully with 436 passes and two known Git batch-check breakages.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck twolevel blobguard manifestguard treesources |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/treesources/check.sh negative
docker exec "$box" bash /rt/rattle/treesources/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck|twolevel|blobguard|manifestguard|treesources)/' evidence/treesources/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3100-ls-tree-restrict.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1006-cat-file.sh` in the test directory.
The [check script](../../treesources/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
