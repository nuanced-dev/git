# Recursive tree file names

Join an empty root or a raw parent path to one component. Insert a slash
only below the root. Require a single valid component and a valid result
of at most 16 components and 4,094 bytes. Emit exactly the joined bytes
and one NUL. Walk trees in stored order and emit only leaf paths.

Compare complete output and exit status with Git. Challenge shared trees,
raw names, prefix ordering, truncation, invalid components, depth and
aggregate budgets. Reject unreadable subtrees without partial output.

## Scope and boundaries

Run `python3 /path/to/treefiles/cli.py --git-dir DIR ls-tree -rz --name-only TREE`
in the sibling layout below. Supply a full lowercase SHA-1 tree ID in a
stable private repository. The [driver](../../treefiles/cli.py) counts the
root and each subtree occurrence toward 128 visits, including repeated IDs.
It permits up to 128 file rows. Each tree must satisfy the [M22 profile](../listtree/README.md).
Mode 100644 identifies a leaf. Listing names requires no blob reads.
Directories never emit a row. An error exits 2 before writing any output.

The checked kernel covers one join and validation with an exactly sized
buffer. Python controls traversal, parses M22 rows, chooses modes, enforces
aggregate limits and buffers output. Trust those operations, CLI framing,
the Rattle toolchain and specifications, filesystem, zlib and hashlib.
The end-to-end test checks their composition. This command takes a tree
directly and excludes revision parsing, packed objects and pathspecs.

## Proof review

The [failed attempts](attempts.log) exposed unchecked capacity arithmetic
and an equality step the automatic tactic could not close. The wrapper now
bounds input lengths before adding them. The [explicit proof](../../treefiles/proofs/Lib.antt)
uses substitution to carry the validator's result from the actual buffer
to the specified join. The [kernel](../../treefiles/src/lib.rt) establishes
that equality by copying the two slices and the separator. The acceptance
condition in the [specification](../../treefiles/specs/Lib.antt) still checks
both component and joined path. The [optimized build](build.log) passed
and the [negative control](negative.log) failed the join proof when a dot
replaced the slash.

[Upstream checks](upstream.log) passed all 19 t3101 and 60 t3105 tests
on Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

## Results

The [checked run](checked.log) matched three tested binaries to their
verdicts. All 54 input hashes matched the checkout and all 45 dependency
inputs matched the published parent. The [differential test](../../treefiles/test.py)
matched Git's output bytes and exit status on five listings, including
a shared subtree, a 4,094-byte path at depth 16 and 128 files.

Git also listed a 4,095-byte path and a 17-component path, both outside
this profile. The candidate refused six invalid names, four broken subtrees,
129 files and a shared tree exceeding the visit budget. No rejected case
produced partial output. See the [24-second demo](demo.mp4).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile frames unframe loosepath looseread trees oidcodec listtree treefiles |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/treefiles/check.sh negative
docker exec "$box" bash /rt/rattle/treefiles/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|frames|unframe|loosepath|looseread|trees|oidcodec|listtree|treefiles)/' evidence/treefiles/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3101-ls-tree-dirname.sh` in the test directory. Repeat with t3105-ls-tree-output.sh.
The [check script](../../treefiles/check.sh) assembles sibling
packages, copies the tested binaries and runs the temporary repository test.
Use only disposable repositories. This writes objects.
