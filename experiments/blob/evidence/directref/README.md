# Milestone 18 · direct loose branches

Read one direct branch under `refs/heads/` in a trusted SHA-1 Git
directory. Accept a short name matching `[a-z][a-z0-9-]{0,62}`.
Require exactly 40 lowercase hex digits and LF, then verify that the
ID names a readable loose commit before printing it with LF. This
provides a target for a later symbolic HEAD reader.

The [specification](../../directref/specs/Lib.antt) separates valid ID
syntax from target existence. Prove the name predicate, both codec
directions, exact bytes, rejection and recovery. Encoding produces bytes
in memory only. No ref updates, packed refs, symbolic refs or repository
discovery. Valid Git names outside this subset are out of scope.

## Proof and trust boundary

The [total functions](../../directref/src/lib.rt) accept exactly the
specified names, IDs and lines. Encoding uses a 41-byte output buffer.
Decoding returns the initial 40 bytes and proves that appending LF
reconstructs the input. The proof composes both executable directions
on valid IDs and canonical lines, including syntactically valid all-zero
IDs. No digest or object existence premise enters these laws.

The [first run](build.log) left recovery obligations open. The
[accepted build](second.log) uses explicit prefix and suffix lemmas.
The [negative control](negative.log) changes LF to CR in the decoder
and breaks the canonical acceptance proof.

The [reader](../../directref/branch.py) checks the suffix before opening
the file relative to directory descriptors. It rejects symlinks, requires
a regular file and reads at most 42 bytes to detect overflow. The
[loose reader](../looseread/README.md) checks the target digest and frame.
Only the commit type is required here. This does not validate the commit
body or history. Trust includes the model, Rattle and compiler, Rust
driver, Python adapter, filesystem, zlib and SHA-1 library. Assume a
stable, case-sensitive files repository with its own objects directory.
There is no transactional snapshot across the two reads.

## Compatibility

The [first test harness](harness.log) passed a binary packet as a command
argument. Python rejected its embedded NUL before launching the codec.
The [corrected harness](../../directref/test.py) sends packets on stdin.
[Upstream t1403](upstream.log) passed all 12 tests on Git itself.

The [checked run](checked.log) matched both tested executables to their
full verdicts and all 32 package input hashes to the checkout. Compiled
Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` created and advanced
four branches in a temporary repository. All eight reads matched the
loose file, `rev-parse` and `show-ref --hash` byte for byte.

The reader rejected a missing branch, nine invalid requests, four names
Git accepts outside our subset, eight malformed or unsupported lines,
three invalid targets, two symlinks and a FIFO. The codec passed 768
probes covering every byte at the start of a name, inside the name and
at the end of a reference line. [Watch the 24-second recap](demo.mp4).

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
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread directref |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/directref/check.sh negative
docker exec "$box" bash /rt/rattle/directref/check.sh
grep -E '^[0-9a-f]{64}  (blob|frames|unframe|loosepath|looseread|directref)/' evidence/directref/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Run `GIT_TEST_DEFAULT_HASH=sha1 sh t1403-show-ref.sh` in the compiled Git
test directory. For manual use reproduce the layout of
[check.sh](../../directref/check.sh) with both tested candidates.
From their common parent run
`python3 directref/branch.py GIT_DIRECTORY SHORT_NAME`.
Success emits the lowercase ID and LF with exit 0. Lookup failures return 2
with empty stdout.
