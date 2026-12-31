# Milestone 43 · compare and update a loose branch

In a disposable private SHA-1 repository, support one explicit
`update-ref refs/heads/NAME NEW OLD`. Use the [short name
profile](../directref/README.md). Require a readable loose commit for NEW.
Forty zeros in OLD request creation only when the branch is absent.
Otherwise require an exact canonical direct ref with the expected ID.
An existing empty file must never count as absence.

Prove the [decision](../../refupdate/specs/Lib.antt) and exact new line.
Translate create-only OLD to an empty expected ID at the host boundary.
Check under an exclusive sibling lock. Reject stale requests, malformed
or symbolic refs, symlinks and foreign locks. Preserve the old branch on
failure before rename. Compare with Git in independent repositories.

Assume a stable case-sensitive POSIX repository using the files backend,
cooperative writers, disabled reflogs, no hooks, no packed refs, no
worktrees sharing the store and no concurrent maintenance. Exclude
deletion, symbolic updates and transactions spanning multiple names.

## Evidence

With a 41-byte output buffer the [kernel](../../refupdate/src/lib.rt)
accepts exactly the specified branch, presence, old value and proposed
ID combinations. On success it produces the proposed ID plus LF.
The [optimized build](build.log) passed. Comparing the decoded ID with
itself [failed the proof](negative.log). All three tested executables
matched their verdicts and all 39 input hashes matched the checkout in
the [final run](checked.log).

The [initial test](initial.log) found status 2 on refusal where Git
returned 128. Its injected rename failure also lacked keyword argument
support. The [revised test](../../refupdate/test.py) requires exact exit
codes, stdout and branch state against Git at
`dec13ab65fd1479d0d70a320aeac692fd289dcf2`. All nine comparisons passed
after the CLI correction. Error wording is outside scope.

Two create-only writers produced one winner. A foreign lock and injected
write, file sync and rename failures preserved the original ID. The
candidate rejected malformed files, symbolic refs, symlinks and unsupported
names. The [upstream baseline](upstream.log) passed 350 tests across
t1400 and t1404, with four case-insensitive filesystem skips. See the
[24-second demo](demo.mp4).

## Trust boundary

The [host](../../refupdate/update.py) handles the zero sentinel, rejects
deletion, checks the new loose target's commit frame and rejects existing
logs or packed refs. It assumes the stated configuration. It reads the
old value under an exclusive sibling lock using directory descriptors
and no-follow opens. It checks lock identity before cleanup or atomic
rename. Directory sync can fail after publication, so reread before retry.
The proof trusts the supplied observation. File access, locking, target
validation orchestration, packet adapters, hashing, compression, toolchain
and specifications remain trusted. There is no ancestry check.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread directref refupdate |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/refupdate/check.sh negative
docker exec "$box" bash /rt/rattle/refupdate/check.sh
grep -E '^[0-9a-f]{64}  (blob|frames|unframe|loosepath|looseread|directref|refupdate)/' evidence/refupdate/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1400-update-ref.sh` in the test directory.
Repeat with t1404-update-ref-errors.sh.
The [check script](../../refupdate/check.sh) assembles sibling packages
and creates separate disposable repositories. Use only these test
repositories with disabled reflogs. The command changes a branch.
