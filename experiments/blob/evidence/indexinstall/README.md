# Milestone 34 · install a complete index under lock

A caller supplies an expected index snapshot or explicit absence and all
desired stage-zero entries. The host renders the [complete replacement](../indexwrite/README.md)
and reads the current file under an exclusive Git index lock.

Prove the [decision](../../indexinstall/specs/Lib.antt) accepts exactly
when presence and bytes match, the current file if present and proposed
file satisfy the [bounded index profile](../indexfile/README.md) with
supplied digests, and absence carries no bytes. On acceptance skip
replacement exactly when the bytes already match. A stale expectation
must fail even when the desired file is already present.

Exercise Git lock contention, stale writes, interrupted writes, symlinks,
corruption, retries and Git reads in disposable repositories only. Keep
filesystem operations and digest computation outside the proof.

## Proof and trust

The [total decision](../../indexinstall/src/lib.rt) uses milestone 26
for the index envelope. The [optimized build](build.log) checks both
directions of acceptance and the unchanged flag. Removing the old-byte
comparison [failed the proof](negative.log). Matching is by content,
so changes that restore identical bytes are indistinguishable.

The [Python adapter](../../indexinstall/install.py) assumes a private,
stable POSIX Git directory, trusted parent directories and writers
honoring the same lock. It uses exclusive creation, descriptor-relative
access, a bounded regular-file read, no symlink following at the final
components and an identity check on the lock before rename or cleanup.
The identity check does not protect against hostile directory changes.
A new index uses private permissions. Replacement drops cached stat
data and optional extensions and installs the entire requested snapshot.
Callers must supply every entry they want to keep.

The filesystem, locking, hashlib digests, process I/O, packet adapters,
model, compiler and proof tooling remain trusted. Object existence and
crash recovery are outside the theorem. A killed writer can leave a
lock. A directory sync error after rename can leave the new index
visible with uncertain durability. Recheck the actual bytes before retry.

## Results

The [receipt](checked.log) matches both executables to their verdicts
and 57 package hashes to local files. The [tests](../../indexinstall/test.py)
used a disposable repository with Git dec13ab65fd1479d0d70a320aeac692fd289dcf2.
Git and a second adapter call both refused to write under the lock.
Git listed the replacement and wrote the expected tree contents.
A subsequent Git update survived a stale retry.

The [initial fault injection](harness.log) intercepted a subprocess pipe.
After restricting it to regular files, an interruption after seven bytes
left the original intact. Three-byte writes completed. Tests also covered
unchanged inode identity, foreign locks, missing, corrupt and symlink
indexes, failed file sync and rename, and a post-rename directory sync
failure. The [upstream baseline](upstream.log) covers 34 passes on Git
itself. The [24-second demo](demo.mp4) shows the proof control and tests.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/indexinstall/check.sh negative
docker exec "$box" bash /rt/rattle/indexinstall/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall)/' evidence/indexinstall/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t2107-update-index-basic.sh` in the test
directory. Repeat with t0090-cache-tree.sh. The test runs the Python
adapter in a temporary repository. Its API takes a standalone Git
directory, expected bytes or None for absence and a complete snapshot
in the [milestone 33 packet format](../indexwrite/README.md#replay).
