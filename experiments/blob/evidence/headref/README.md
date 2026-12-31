# Milestone 19 · resolve HEAD

Read a single regular HEAD file from a trusted SHA-1 Git directory.
Accept either `ref: refs/heads/NAME` followed by LF or a detached full
lowercase ID followed by LF. Use the [direct branch profile](../directref/README.md).
The [specification](../../headref/specs/Lib.antt) requires exact tag
and payload recovery. Reconstruct every accepted line byte for byte.

A symbolic line can be well formed even when the branch is unborn.
Resolve only one level, require a loose commit at the target and return
its full ID with LF. No updates, packed refs, symbolic chains or linked
worktree discovery.

## Proof and trust boundary

The [total decoder](../../headref/src/lib.rt) proves success for both
canonical forms and selects the correct tag in each case. On success
the tag determines which syntax holds, the exact payload and how to
reconstruct all original bytes. Length alone cannot distinguish the
forms. A 24-byte branch name makes the symbolic line exactly 41 bytes.

The [first attempt](build.log) needed explicit list identities for the
prefix and final newline. The [accepted proof](second.log) established
reconstruction. The [strengthened proof](tag.log) additionally states
the tag for each input language. The [negative control](negative.log)
mislabels a symbolic branch as detached and fails the theorem.

The [host](../../headref/head.py) reads at most 81 bytes to enforce
the 80-byte limit and rejects symlinks and nonregular HEAD files.
It uses the previous branch reader for one direct branch, or checks
a detached ID against its [loose object](../looseread/README.md).
The target must have a commit frame. Body grammar and history are
outside scope. Trust includes the model, Rattle and compiler, Rust
driver, Python resolution, filesystem, zlib and SHA-1 computation.
Assume stable files in a standalone case-sensitive files repository.

## Compatibility

The [checked run](checked.log) matched all three tested executables to
their verdicts and all 38 package hashes to the checkout. The [tests](../../headref/test.py)
compared compiled Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` in a
temporary repository. Six resolved IDs matched `rev-parse --verify HEAD`
and the fixture, including a branch update, names of 1, 24 and 63 bytes
and detached HEAD. The tag and payload agreed with the files and
`symbolic-ref`. Unborn HEAD decoded but resolution failed as expected
with empty output, adapter exit 2 and Git exit 128.

Tests rejected a nested branch that Git accepts, 13 malformed or excluded
lines, every single-byte NUL substitution and every proper prefix of
the 21-byte main line. The reader rejected a tree target, missing target,
symbolic chain, missing HEAD, symlink and FIFO. [Upstream t1401](upstream.log)
passed all 27 checks on Git itself. [Watch the 24-second recap](demo.mp4).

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
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread directref headref |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/headref/check.sh negative
docker exec "$box" bash /rt/rattle/headref/check.sh
grep -E '^[0-9a-f]{64}  (blob|frames|unframe|loosepath|looseread|directref|headref)/' evidence/headref/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Run `GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh` in the compiled Git
test directory. For manual use reproduce the layout of
[check.sh](../../headref/check.sh) with all three tested candidates.
From their common parent run
`python3 headref/head.py GIT_DIRECTORY`.
Success emits the lowercase ID and LF with exit 0. Lookup failures return 2
with empty stdout.
