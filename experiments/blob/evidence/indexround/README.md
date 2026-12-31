# Milestone 30 · recover a written index entry

For every [supported ID and path](../indexencode/README.md) and any byte
suffix, prove the [reader](../indexentry/README.md) accepts the
[writer output followed by that suffix](../../indexround/specs/Lib.antt).
Require exact ID, path and untouched remaining bytes. Do not assume the
reader succeeds, that the suffix parses or that the next entry is sorted.

Connect both checked executables in one kernel given enough output space.
Challenge boundaries using adjacent records, extensions and checksums
from Git. Only synthetic stage-zero mode 100644 version 2 records are
written. Stat fields other than mode remain zero.

## Proof and limits

The [inverse lemma](../../indexround/proofs/Lib.antt) recovers the ID
at offset 40 and reconstructs the two-byte path length at offset 60.
Starting at 62 it splits off that exact path and proves the next one
to eight bytes are zero. Removing those bytes leaves the original
suffix even if it starts with zero. The [total kernel](../../indexround/src/lib.rt)
writes the entry with milestone 29, appends the supplied bytes, then
runs milestone 24 on precisely that slice. Its capacity assumptions
are 4,160 scratch bytes and at least 4,160 output bytes plus the suffix
length. Success is equivalent to the writer's input predicate.

The [initial build](initial.log) left recovery unproved. After adding
the lemma and fixing a [reserved identifier](binder.log), the checker
accepted the [optimized build](build.log). Swapping the path and suffix
in the result [exhausted proof search](swap.log). This is inconclusive
on its own. A one-byte path and empty suffix distinguish those fields.

The proof trusts the model, checker and compiler. The Rust packet adapter
and I/O remain trusted. Recovery does not establish that the ID names
a blob or that any remaining records, extensions or checksum are valid.
A Git entry with nonzero stat fields need not serialize back identically.

## Results

Putting the suffix first [failed the concatenation contract](negative.log).
After restoration the [tested binary matched its verdict](checked.log).
The [test](../../indexround/test.py) checked stage rows and raw entries
against Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 in a temporary
repository. All 24 suffixes matched across two 12-entry indexes. The
last suffix grew from 20 to 106 bytes when Git added a cache tree.
Twelve synthetic cases and six rejection cases passed. The
[upstream baseline](upstream.log) covers 34 tests on Git itself.
The [24-second recap](demo.mp4) shows the boundary and proof control.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexencode indexround |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/indexround/check.sh negative
docker exec "$box" bash /rt/rattle/indexround/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexencode|indexround)/' evidence/indexround/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t2107-update-index-basic.sh` in the test
directory. Repeat with t0090-cache-tree.sh. The candidate reads a
20-byte ID, a two-byte big-endian path length, the raw path and any
suffix on stdin. Success returns the recovered ID, path, NUL and
suffix. Rejection exits 2 with no output.
