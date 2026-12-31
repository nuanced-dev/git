# Milestone 38 · write a flat tree from the index

Read an existing supported SHA-1 v2 index through the
[ordered snapshot](../indexsnapshot/README.md). For each raw ID and path
construct a regular tree entry. Require at most 128 entries, strictly
increasing unsigned names, single components of 1–255 bytes without
NUL or slash, 20-byte IDs and at most 9,999 tree bytes. Prove exact
acceptance and output of the [tree kernel](../../flattree/specs/Lib.antt)
on those entry inputs, including the empty sequence.

Check that each target is a readable bounded loose blob before publishing
the tree. Compare IDs, object bytes and exit status with Git in disposable
repositories. Exercise the byte limit, non-UTF-8 names, changed staging,
nested paths, invalid targets and malformed inputs. Preserve the index.

## Evidence

The [Rattle kernel](../../flattree/src/lib.rt) measures and checks the
entries, then passes the exact output slice to the tree encoder.
The [build](build.log) checked the optimized verdict with fallback disabled.
Rejecting a valid 9,999-byte tree [failed the proof](negative.log).
After restoration all four executable copies matched their verdicts.
All 79 package hashes in the [receipt](checked.log) matched the checkout.

The [differential test](../../flattree/test.py) used separate repositories
and Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2`. An empty input
to update-index [left the index absent](absent.log) in the first fixture.
Using read-tree --empty supplied the intended empty index. All six
comparisons matched Git write-tree output and status, stored tree bytes
and retry IDs, including changed staging, binary names, 128 paths and
9,999 bytes. The candidate left the index untouched. It refused nested
paths, a 10,000-byte tree, missing and non-blob targets, a damaged index
and eight invalid packets. These are profile checks. Git can handle
nested paths and larger trees. The [upstream baseline](upstream.log)
passed all nine t1010 tests against Git. The [24-second demo](demo.mp4)
shows selected checks.

## Trust boundary

The theorem starts with typed entries and at least 9,999 output bytes.
The [host](../../flattree/flat.py) composes the snapshot, [packet
adapter](../../flattree/main.rs), [loose reader](../looseread/README.md)
and [tree writer](../treewrite/README.md). This trusts the adapters,
sequencing, filesystem, SHA-1 library, zlib, specifications and proof
toolchain. Use a stable, private, standalone test repository with a
supported index and bounded loose blobs. No packed objects, cache-tree
updates, worktree traversal or general repository validation are covered.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexfile indexsnapshot frames unframe loosepath looseread loosewrite trees treewrite flattree |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/flattree/check.sh negative
docker exec "$box" bash /rt/rattle/flattree/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexfile|indexsnapshot|frames|unframe|loosepath|looseread|loosewrite|trees|treewrite|flattree)/' evidence/flattree/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1010-mktree.sh` in the test directory.
The script places the shared `loosewrite/write.py` beside the tree
writer executable. From a disposable repository root with the sibling
packages laid out as in [check.sh](../../flattree/check.sh), invoke
`python3 /path/to/flattree/flat.py write-tree`. This can create a loose tree.
