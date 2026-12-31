# M99 · Check every source file against its commit

A tree and its files can agree perfectly while belonging to the wrong revision. The [checker](../../commitsources/src/lib.rt) takes an explicit commit ID, validates its loose commit frame and passes the decoded tree ID directly to the [complete source checker](../treesources/README.md). The tree packet has no field for a caller to override that ID.

## Proof and trust

The total checker accepts exactly when the [specified relation](../../commitsources/specs/Lib.antt) holds, given the declared scratch space. The [commit selector](../readhead/README.md) must accept, and the supplied tree, file list, source bytes and blob frames must satisfy M98 for the tree named by that commit.

The profile covers loose SHA-1 objects with supported bodies up to 9,999 bytes and 1 to 128 regular files at the root or one directory below it. The caller chooses the commit. This check establishes neither branch membership nor ancestry. The [reader](../../commitsources/files.py) uses a tentative tree ID to fetch objects and returns length-prefixed path and content pairs only after acceptance. Filesystem access, inflation, digest computation, packet handling, output, specifications and toolchain remain trusted.

## Evidence

The [optimized build](build.log) passed. Substituting the commit ID for the decoded tree ID [failed the proof](negative.log). The [tested executable](checked.log) matched the full verdict byte for byte. All 114 source hashes matched, including 105 inputs from the public parent.

The [fixture](../../commitsources/test.py) compared five snapshots with recursive ls-tree and cat-file from Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` in a disposable repository. Cases included a merge, repeated trees, shared subtrees, raw names, empty files and 9,999-byte blobs.

Both whole-tree substitutions failed even with matching file contents. Seven packet mutations failed, as did a malformed commit, a blob containing commit bytes, unsupported trees and invalid requests. Replacing a stored commit or removing a blob left output empty. The [24-second demo](demo.mp4) summarizes the checks.

All three [upstream suites](upstream.log) exited successfully with 474 passes and two known Git batch-check breakages.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck twolevel blobguard manifestguard treesources commitlink commits readhead commitdiff/diff.py commitsources |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/commitsources/check.sh negative
docker exec "$box" bash /rt/rattle/commitsources/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck|twolevel|blobguard|manifestguard|treesources|commitlink|commits|readhead|commitdiff|commitsources)/' evidence/commitsources/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3100-ls-tree-restrict.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1006-cat-file.sh` in the test directory.
The [check script](../../commitsources/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
