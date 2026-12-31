# M146 · Create commit objects from the staged decoder

In a private disposable SHA-1 repository, run `python3 /path/to/stagedcommit/create.py [-p PARENT] -m MESSAGE`. The [adapter](../../stagedcommit/create.py) invokes [write-tree](../largelevel/README.md) on the current index, consumes its output directly and prints the new commit ID. The [24-second recap](demo.mp4) uses the [comparison log](checked.log).

The [test](../../stagedcommit/test.py) stages all 14 files in experiments/blob/trees from public commit `cf39e2b2df82a5c4e0d4a7eb9f9d22955f67681a`. It creates a new history with fixed test metadata in each of two disposable repositories.

| Snapshot | ID from both implementations |
| --- | --- |
| Original | `1af10b580cb4bc582e384947442b6d55d998e6a5` |
| Edit src/lib.rt | `7d824398dad3c844ea490c263640047a510ab24c` |
| Restore original tree | `80ba0df3ccfe1476577c3d10a454a68ea09b594e` |

## Proof and trust

For a completed message up to 10,000 bytes, parent field up to 40 bytes, identity up to 255 bytes and at least 9,999 bytes of output space, the [kernel](../../stagedcommit/src/lib.rt) proves the [acceptance rule](../../stagedcommit/specs/Lib.antt) in both directions. It requires a canonical 40-digit lowercase tree ID followed by LF and a commit body shorter than 10,000 bytes. Success returns the exact body for that tree, parent field, identity and message. Dropping the supplied parent [failed verification](negative.log).

The adapter checks the tree and optional parent object types. It trusts subprocess selection and transport, stable loose objects, index traversal, hashing, zlib, filesystem, Rust packet handling, specification and toolchain. M41 completes the UTF-8 message. Both roles use `Test <test@example.org> 1117148400 +0000`. This provides no authentication. [Role regressions](../fixedroles/test.py) and [digest assumptions](../largeblob/README.md) still apply. A failure can leave loose objects. Advancing an attached branch and managing the full repository remain separate operations.

## Checks

The [combined build](build.log) covered 13 candidates. Tested copies matched their verdicts and 175 source hashes matched the checkout. Pinned Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` supplied the source package and ran write-tree and commit-tree in a separate oracle. The candidate ran without Git on PATH. Successful exit, printed ID, raw commit body, parent order and recursive tree listing matched at each step. Only src/lib.rt changed. Strict fsck passed. Commit creation preserved index and HEAD bytes and left refs empty.

Four malformed tree lines, an invalid parent type, a missing parent, an oversized body and three damaged or absent blob cases were refused. [Upstream tests](upstream.log) recorded 71 passes and six skips.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/stagedcommit/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/stagedcommit/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t1100-*sh t3100-*sh t3700-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
