# M86 · Verify file listings across two tree levels

The [checker](../../twolevel/src/lib.rt) verifies an ordered list of file paths and object IDs against the loose root and its immediate subtrees. An empty directory contributes no files. When two directory names share a tree, each name contributes its own prefixed paths.

## Scope and trust

The total function accepts exactly the [specified relation](../../twolevel/specs/Lib.antt). M85 checks the root and child frames and their listings. Each regular root entry consumes one matching pair. Each directory consumes a group the size of its child listing. Every group entry must be a regular file with the exact directory name, slash, child name and ID. The checker requires all lists to end together.

The profile allows 128 files total, 128 entries per tree, 9,999 bytes per tree body and 255 bytes per component. The caller provides 128 slots, a 41-byte path buffer and scratch buffers of at least 10,009 and 10,011 bytes. The checker uses a 511-byte local path buffer. It rejects deeper directories and does not open blobs.

The [driver](../../twolevel/files.py) retrieves and inflates loose objects, supplies SHA-1 digests over complete frames and proposes the listing. The host formats the accepted pairs for output. These host operations, input framing, I/O, specifications and the toolchain remain trusted.

## Evidence

The [build](build.log) passed. Removing child file ID equality [broke the theorem](negative.log). The [tested executable](checked.log) matched its verdict. All 77 package hashes matched locally, including 68 checked against the public parent.

The [disposable repository test](../../twolevel/test.py) matched status and bytes for seven `git ls-tree -rz` comparisons with Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`, including a 511-byte path and 128 files. The checker rejected nine altered lists. The driver refused 129 files, a third level and a corrupt final subtree with empty stdout. All 90 [upstream tests](upstream.log) passed on Git.

[Watch the 24-second recap](demo.mp4).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck twolevel |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/twolevel/check.sh negative
docker exec "$box" bash /rt/rattle/twolevel/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck|twolevel)/' evidence/twolevel/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../twolevel/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
