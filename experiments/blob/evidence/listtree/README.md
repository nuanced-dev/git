# Milestone 22 · list one tree with NUL separators

Support `--git-dir DIR ls-tree -z TREE_ID` for a full lowercase SHA-1
ID and a [bounded loose tree](../tree-codec/README.md). Emit nonrecursive
records in stored order. Preserve names as raw bytes. Do not dereference
child objects. Reject malformed trees before printing any bytes.

The [specification](../../listtree/specs/Lib.antt) uses the printed
six-digit mode, type, [40 lowercase hex digits](../oidcodec/README.md),
TAB, name and NUL. Prove exact rows, their concatenation and acceptance
on the original body with adequate buffers. No pathspecs, quoting,
abbreviations, alternate formats or revision parsing.

## Proof and trust boundary

The [total function](../../listtree/src/lib.rt) decodes the entire body,
calculates its listing length, then writes that many bytes. The result
flag is equivalent to the bounded tree profile. On success the returned
length and corresponding prefix equal the specified size and listing.
Each row contributes 54 bytes plus its name. At least 28 bytes per input
entry imply at most 357 entries. The driver provides 357 slots, 9,999
bytes of scratch and a conservative 357 × 309 bytes of output space.

The [first run](build.log) needed an explicit list lemma to recover
the written prefix of the oversized buffer. The [accepted proof](second.log)
uses that lemma. Changing TAB to space [broke the theorem](negative.log).

The [CLI](../../listtree/cli.py) uses the [loose reader](../looseread/README.md)
to check the requested object, its digest and its tree type. Trust includes
the model, Rattle and compiler, drivers, Python glue, filesystem, SHA-1
calculation and zlib. A successful listing does not imply that child
objects exist. Only a standalone loose SHA-1 object store is supported.

## Compatibility

The [checked run](checked.log) matched both tested executables to their
full verdicts and 42 package hashes to the checkout. The [test](../../listtree/test.py)
compared both body and CLI outputs with compiled Git at
`dec13ab65fd1479d0d70a320aeac692fd289dcf2` in a temporary repository.

All five listings matched byte for byte with exit 0. Cases included an
empty tree, a subtree, mixed entries with a directory ordered between
files, a missing child and a 9,999-byte tree producing 344 records and
19,287 output bytes. Names included TAB, LF, non-UTF-8 and 255 bytes.
Ten malformed or excluded trees yielded no partial output. The CLI
also rejected four excluded or invalid sources and a missing `-z`.
Git accepts uppercase IDs and executable file modes outside our subset.
[Upstream t3105](upstream.log) passed all 60 checks on Git itself.
[Watch the 24-second recap](demo.mp4).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar. For the upstream suite use the
[separate test helper build](../commit-codec/README.md#replay).

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread trees oidcodec listtree |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/listtree/check.sh negative
docker exec "$box" bash /rt/rattle/listtree/check.sh
grep -E '^[0-9a-f]{64}  (blob|frames|unframe|loosepath|looseread|trees|oidcodec|listtree)/' evidence/listtree/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Run `GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the compiled
Git test directory. Reproduce the layout of [check.sh](../../listtree/check.sh)
with both tested candidates. From their common parent run
`python3 listtree/cli.py --git-dir DIR ls-tree -z TREE_ID`.
Success emits raw records with exit 0. Lookup or validation failures
return 2 with empty stdout.
