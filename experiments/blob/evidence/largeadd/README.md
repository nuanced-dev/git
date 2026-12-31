# M144 · Stage the real tree decoder package

Run `python3 /path/to/largeadd/add.py add -- src/lib.rt` from a private SHA-1 repository holding the decoder package. The [24-second recap](demo.mp4) shows results from the [recorded run](checked.log). The [test](../../largeadd/test.py) staged all 14 files from the public experiments/blob/trees subtree at `cf39e2b2df82a5c4e0d4a7eb9f9d22955f67681a`, one literal path at a time, then replaced the 11,268-byte decoder with an 11,283-byte edit.

| State | Tree ID from Git on both indexes |
| --- | --- |
| Original and restored | `db01295d56de75de1d40ee8b8cda66a28a5eddf4` |
| Edited | `673001248c2248a56bb1b554656f7a1b5f3aa660` |

## Scope and trust

The [kernel](../../largeadd/src/lib.rt) proves the [eligibility rule](../../largeadd/specs/Lib.antt), exact short or five-digit frame and empty output on refusal with 100,010 bytes of output space. It accepts M37 literal paths, mode 100644 and 0–99,999 bytes. The [negative control](negative.log) wrongly excluded the last supported length. The proof failed as expected. The [combined build](build.log) covered all seven executables. Their tested copies matched their verdicts and 114 source hashes matched the checkout.

The [adapter](../../largeadd/add.py) trusts file observations, hashing, zlib, packet transport, object publication, locking, index replacement and the toolchain. It checks agreement with [M143](../largewrite/README.md) before [updating the index](../indexupdate/README.md). A failed update can leave a loose blob. Use a stable, private, case-sensitive repository with a supported SHA-1 v2 index, no nested repositories, attributes, filters, ignores or line-ending conversions. Prior [role regressions](../../fixedroles/test.py) remain separate. Build provenance and mapping of tools to roles remain trusted.

## Git comparison and gap

Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` unpacked the input and staged the same files in a separate oracle. The candidate ran without Git on PATH. Successful exit and empty stdout matched. NUL-delimited staged listings matched after each add. Git recovered every staged body and compared trees, including after repeating and restoring the edit. The other 13 entries stayed unchanged. Five binary boundaries passed. Oversized input, executable mode, symlink, traversal, metadata and lock challenges left the index unchanged. Strict fsck passed. [Upstream tests](upstream.log) had 102 passes and 10 skips.

Pinned Git ran write-tree on both indexes. Extending [the nested tree writer](../nestedtree/README.md) to validate the larger loose blob is the next operation. This test covers a package extracted from the repository, with no claim about staging the full repository root.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/largeadd/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/largeadd/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t3700-*sh t2107-*sh t1007-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
