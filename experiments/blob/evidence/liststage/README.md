# Milestone 28 · list staged object IDs

For an existing [supported index](../indexfile/README.md), reproduce
`--git-dir DIR ls-files --stage -z` in stored order. Each row is
`100644`, space, 40 lowercase hexadecimal digits from the entry's
20 bytes, space, stage `0`, TAB, the raw path and NUL. An empty index
produces no bytes. Neither worktree files nor object contents are inputs.

Prove success exactly on the supported language given a supplied digest
and adequate space, and exact [output bytes and length](../../liststage/specs/Lib.antt).
Compare against Git when only an ID changes, and when worktree changes
leave the index intact. Reject conflict stages and malformed records
before emitting any row.

## Proof and trust boundary

A row needs 50 metadata bytes, up to 4,094 path bytes and one terminator.
The caller supplies at least 530,560 bytes for 128 rows. The
[implementation](../../liststage/src/lib.rt) uses the existing
[ID formatter](../oidcodec/README.md). The [initial proof](attempt.log)
left buffer split obligations open. Explicit length tactics hit
[search limits](limits.log), so the fixed metadata has its own contract.

Trust includes the model, verifier, compiler, Rust I/O, [host](../../liststage/cli.py),
regular index read and hashlib SHA-1 computation. Assume a stable standalone
SHA-1 Git directory. The version 2 index must exist, fit in 1 MiB and
have a matching checksum. Optional extension internals remain opaque.
Only stage-zero regular files with mode 100644 are supported.

The [header-only split](header.log) still left the recursion proof
unresolved. The final specification groups the same bytes by row,
using associativity of concatenation. The recursive writer splits off
one complete row and delegates its formatting. Neither the profile nor
the required output changed.

## Results

The [full build](build.log) checked the total implementation and optimized
candidate with fallback disabled. Printing stage 1 broke the header proof.
The [first control](control-first.log) correctly failed verification but
the harness still looked for the old recursive output obligation. The
[corrected control](negative.log) requires the header failure explicitly.

After restoration the [checked executable](checked.log) matched the verdict
byte for byte. The [test](../../liststage/test.py) compared output and
success status against Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 on
six temporary index snapshots and independently constructed the rows
from known file contents. All matched. Staging a binary change replaced
the ID for the same path. Removing the worktree file left the staged ID
intact. Coverage included an empty index, raw names, a cache tree and
128 entries. The [24-second demo](demo.mp4) shows the ID transition
with tabs expanded for display.

A bad checksum and seven structural faults with fresh checksums produced
no partial output. Git listed all three conflict stages and accepted
129 entries and a missing index. These cases exceed this profile.
The [upstream baseline](upstream.log) records 29 passing tests on Git
itself across t3004, t3012 and t3013.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexfile oidcodec liststage |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/liststage/check.sh negative
docker exec "$box" bash /rt/rattle/liststage/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexfile|oidcodec|liststage)/' evidence/liststage/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run t3004, t3012 and
t3013 with `GIT_TEST_DEFAULT_HASH=sha1` in the test directory.
With the verdict-matched candidate beside cli.py, run
`python3 liststage/cli.py --git-dir DIR ls-files --stage -z` from the package parent.
The candidate reads a 20-byte supplied digest followed by the entire index.
