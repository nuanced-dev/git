# M85 · Verify the root and its immediate subtrees together

The [checker](../../rootcheck/src/lib.rt) decodes the requested loose root frame and passes its payload directly to the child checker. There is no second parent body for the host to supply.

## Scope and trust

The total function accepts exactly the [specified relation](../../rootcheck/specs/Lib.antt). M11 requires the canonical path and supplied digest to match the requested ID. The frame must be a tree. M84 verifies the complete listing against that payload and checks one named child frame and listing for every directory in order.

Each tree supports 128 entries and a 9,999-byte body. The function reuses 128 slots, a 41-byte path buffer and scratch buffers of at least 10,009 and 10,011 bytes. It checks the root and immediate subtrees. It does not open grandchildren or blobs.

The [driver](../../rootcheck/dirs.py) loads the root once, prepares child records and submits one batch. The host remains responsible for object retrieval, inflation, SHA-1 computation over each complete frame and output formatting. The proof also trusts input framing, I/O, specifications and the toolchain. The driver requires readable immediate subtrees even when Git can list their names from the parent alone.

## Evidence

The [build](build.log) passed. Ignoring the root type [broke the theorem](negative.log). The [tested executable](checked.log) matched its verdict. All 73 package input hashes matched locally, including 64 checked against the public parent.

The [disposable repository test](../../rootcheck/test.py) matched status and bytes for seven `git ls-tree -d -z` comparisons with Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`, including 128 names sharing a subtree. The checker rejected four root substitutions, a blob holding the same tree bytes and nine invalid child batches. A swapped, corrupt or missing final subtree caused refusal with empty stdout. All 90 [upstream tests](upstream.log) passed on Git.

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
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/rootcheck/check.sh negative
docker exec "$box" bash /rt/rattle/rootcheck/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck)/' evidence/rootcheck/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../rootcheck/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
