# Milestone 35 · recover staged IDs and paths

For every [supported version 2 index](../indexfile/README.md) and matching
supplied digest, recover the ordered [snapshot packets](../../indexsnapshot/specs/Lib.antt)
used by [the index writer](../indexwrite/README.md). Each contains a
20-byte ID, two-byte big-endian path length and the exact path bytes.
Accept exactly the reader profile given adequate space. Prove the full
output prefix and length, including the empty case.

The projection intentionally omits cached stat fields, padding, optional
extensions and the trailer. Compare packets independently with Git stage
rows and test rewriting compatible snapshots in separate indexes. Require
identical staged paths, IDs and tree IDs. Do not install changes.

## Proof and trust

The [total kernel](../../indexsnapshot/src/lib.rt) validates the entire
input with milestone 26, measures the declared entries, then copies
each ID, big-endian length and name in stored order. It requires at least
526,848 output bytes for up to 128 entries. The [optimized build](build.log)
checks both directions of acceptance and the exact used prefix.
Reversing the length bytes [failed the row proof](negative.log).

Trust includes the model, checker, compiler, packet adapters and
[host](../../indexsnapshot/snapshot.py) computation of SHA-1. The proof
covers projection. Rewriting through milestone 33 is tested separately.
The reader accepts structurally valid ordered entries even when there
is a file/directory conflict. The writer rejects such snapshots.
Optional extension semantics and object availability are unchecked.
Do not use this projection alone to preserve metadata such as conflict
resolution history when updating a general Git index.

## Results

The [receipt](checked.log) matches both executables to their verdicts
and 58 package inputs to local files. The [tests](../../indexsnapshot/test.py)
used Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 in an isolated
repository. Six projections matched packets independently built from
Git stage rows. Each rebuilt index projected to the same bytes and Git
produced identical stage listings and tree IDs on separate copies.

Unstaged edits and a cache tree left the projected bytes unchanged.
Restaging one file changed the tree. The maximum case occupied all
526,848 output bytes. Seven malformed or unsupported indexes yielded
no output, including damaged final padding with a recomputed checksum.
All 44 [upstream baseline tests](upstream.log) passed on Git itself.
The [24-second recap](demo.mp4) shows the proof control and comparisons.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexsnapshot |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/indexsnapshot/check.sh negative
docker exec "$box" bash /rt/rattle/indexsnapshot/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexsnapshot)/' evidence/indexsnapshot/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3013-ls-files-format.sh` in the test
directory. Repeat with t0090-cache-tree.sh. With the checked binary
beside snapshot.py, pipe an existing index to `python3 snapshot.py`.
Success emits [writer packets](../indexwrite/README.md#replay).
Rejection exits 2 with empty stdout.
