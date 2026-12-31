# Milestone 39 · group staged paths by directory

Given a validated sequence of at most 128 staged regular files, split
off the first root entry. A file consumes one row. A directory consumes
the maximal leading run whose first component equals the same raw name
and is followed by a slash. Return the exact component, kind, count
and remaining slice. Empty input has no groups.

The [specification](../../treegroup/specs/Lib.antt) requires every row
in the run to belong and the first remaining row to fall outside it.
Exercise directory neighbors like `a.c`, `a/b` and `ab`, nested paths,
raw bytes, the count bound and invalid ordering. Check root groups
against Git ls-tree and their contents against Git write-tree --prefix.

## Results

The [initial attempt](initial.log) left byte equality unresolved. Adding
the existing same_bytes lemma closed that obligation in the [proof](../../treegroup/proofs/Lib.antt).
The [optimized build](build.log) passed. Removing the name comparison
[failed the proof](negative.log). On restoration the [tested executable](checked.log)
matched the full verdict byte for byte and all 46 package hashes matched
the checkout.

The [differential test](../../treegroup/test.py) compared seven root
listings and nine directory projections with Git at
`dec13ab65fd1479d0d70a320aeac692fd289dcf2`. It checked group order,
kind, names and counts by comparing the corresponding staged paths with
the recursive leaves of each subtree. Both 128 files under one directory
and 128 separate files matched. An absent prefix produced no group and
Git rejected the prefix request. Ten invalid or unsupported packets were
refused. The [upstream baseline](upstream.log) passed 95 tests including
the partial tree cases in t0000. See the [24-second demo](demo.mp4).

## Trust boundary

The [kernel](../../treegroup/src/lib.rt) takes the first path and the
remaining entries separately. It proves the component and directory flag
using the bounded split, counts additional matching rows and returns
the exact suffix after dropping them. A regular file consumes zero
additional rows. Maximality concerns the leading run. The
[CLI](../../treegroup/main.rs) first checks ordering, path syntax and
conflicts with [indexpaths](../indexpaths/README.md). Its packet parsing,
iteration, addition of the first row and output formatting are trusted,
along with the specifications and proof toolchain. Git supplies the staged
paths in these tests. This step does not write objects or prove recursive
tree construction.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths treegroup |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/treegroup/check.sh negative
docker exec "$box" bash /rt/rattle/treegroup/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|treegroup)/' evidence/treegroup/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t0000-basic.sh` in the test directory.
The CLI accepts [snapshot packets](../indexsnapshot/README.md) on stdin.
Each output record starts with three bytes giving the directory flag,
total rows consumed and name length. The raw component follows.
