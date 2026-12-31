# Milestone 40 · write a nested tree from staged files

Starting from a supported stage-zero SHA-1 snapshot, recursively group
paths and write subtrees before their parents. Require readable bounded
loose blobs. Keep the original index unchanged.

For each level, [specify](../../nestedtree/specs/Lib.antt) exact
acceptance for up to 128 entries of either supported mode with clean
1–255 byte names, 20-byte IDs, strictly increasing Git sort keys and
at most 9,999 encoded bytes. Append slash for directory keys and NUL
for file keys. Prove exact output and length. Check raw-name uniqueness
separately in the tree writer before publication.

Compare root IDs, recursive listings and every stored tree body with Git
in separate temporary repositories. Include adjacent file and directory
prefixes, changed staging, raw names, depth 16, malformed targets and
the size boundary. The host controls recursion and filesystem effects.

## What the proof covers

The [kernel](../../nestedtree/src/lib.rt) checks entry shape and strict
sort keys, computes the exact length and writes a mixed tree level into
a buffer of at least 9,999 bytes. A file uses 28 fixed bytes and a
directory uses 27. For example, file `a.c` sorts before directory `a`
because dot precedes slash. The [negative control](negative.log) made
all keys use the file terminator. Rattle rejected it. The [first build](initial.log)
caught a type error in the packet length guard. The corrected
[build](build.log) checks the actual remaining byte count before slicing.

The [host](../../nestedtree/nested.py) reads one [snapshot](../indexsnapshot/README.md),
checks blob targets, [groups paths](../treegroup/README.md) and removes
one directory component for each recursive call. The [tree writer](../treewrite/README.md)
checks each body again, including all-pairs raw-name uniqueness. Strict
sort keys alone would allow both file `a` and directory `a`.

The recursive composition, packet adapters, filesystem, SHA-1, zlib,
toolchain and specifications remain trusted. Use a stable private SHA-1
test repository with a supported v2 index and loose objects. No cache-tree
updates or pack reads. A rejected parent can leave unreferenced subtrees.

## Results

The [receipt](checked.log) records all five executable copies matching
their verdicts. All 100 package hashes matched the checkout. The
[differential test](../../nestedtree/test.py) compared eight snapshots
against Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` in independent
repositories. Root IDs, successful exit statuses, recursive listings,
root and subtree bytes and retry results all matched. The original
index bytes remained unchanged. Cases included 16 components, 128 files
and a 9,999-byte root. Changing one nested file changed the root ID.

The candidate refused 17 components, a 10,000-byte tree, missing and
wrong-type targets, a corrupt index and eight invalid level packets.
These limits describe this profile. The [upstream baseline](upstream.log)
passed nine t1010 tests against Git. The [24-second demo](demo.mp4)
shows the order mutation and selected results.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexfile indexsnapshot indexencode indexsequence indexpaths treegroup frames unframe loosepath looseread loosewrite trees treewrite nestedtree |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/nestedtree/check.sh negative
docker exec "$box" bash /rt/rattle/nestedtree/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexfile|indexsnapshot|indexencode|indexsequence|indexpaths|treegroup|frames|unframe|loosepath|looseread|loosewrite|trees|treewrite|nestedtree)/' evidence/nestedtree/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1010-mktree.sh` in the test directory.
The script places the shared `loosewrite/write.py` beside the tree
writer executable. From a disposable repository root with the sibling
packages laid out as in [check.sh](../../nestedtree/check.sh), invoke
`python3 /path/to/nestedtree/nested.py write-tree`. This can create a loose tree.
