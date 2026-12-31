# Milestone 36 · stage one ID and path

Given a [compatible snapshot](../indexpaths/README.md), insert a
stage-zero file in byte order or replace its ID at the matching path.
The [specification](../../indexupdate/specs/Lib.antt) preserves the
preceding entries and the complete untouched suffix. Accept exactly
when both snapshots meet the bounded profile. At 128 entries an existing
path can change but a new one cannot fit.

Compare with Git's `update-index --add --cacheinfo`. Test conflict
rejection, stale expectations and preservation of unrelated staged
changes. Limit installation to absent indexes or supported indexes
with no extensions except a single optional TREE cache. Other extensions
may carry state that a full rewrite would lose.

## Proof and trust

The [total function](../../indexupdate/src/lib.rt) checks the old
snapshot with milestone 32. It copies earlier entries, inserts before
a greater path or replaces the equal one, and copies the untouched
remainder. A 129th temporary slot allows a candidate insertion before
the result is checked against the 128-entry limit. The [optimized
build](build.log) proves exact acceptance and equality of the returned
prefix to the specified update. Retaining the old entry on replacement
[failed that proof](negative.log).

The [host](../../indexupdate/update.py) rejects null IDs, projects the
expected bytes through milestone 35, checks the extension boundary,
then passes the updated packets to milestone 34 for locked installation.
Trust includes the packet adapters, extension check, hashing, filesystem,
proof tooling, model and compiler. The lock protocol assumes cooperative
writers and a private, stable standalone SHA-1 repository. The rewrite
discards cached stat fields and the optional cache tree. Object existence
and worktree contents are outside this ID-based operation.

## Results

The [receipt](checked.log) identifies four verdict-matched executables
and 71 locally verified package inputs. The [tests](../../indexupdate/test.py)
compared eight updates with Git dec13ab65fd1479d0d70a320aeac692fd289dcf2
in a temporary repository. Stage listings and full tree IDs agreed for
creation, insertion at each position, replacement, retry, an unrelated
staged edit and replacement at capacity.

Unstaged edits to another file stayed out of the index. Stale bytes,
file/directory conflicts in both directions, a reserved path, null ID,
unsupported extensions, checksum damage and entry 129 left the original
index intact. The [upstream baseline](upstream.log) covers 13 Git tests.
The [24-second demo](demo.mp4) shows the updates and proof control.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/indexupdate/check.sh negative
docker exec "$box" bash /rt/rattle/indexupdate/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate)/' evidence/indexupdate/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t2107-update-index-basic.sh` in the test
directory. Repeat with t0093-verify-cache-df-gap.sh. The test calls
`update(gitdir, expected, oid, path)` in a private temporary repository.
Pass exact expected bytes or None for absence. The candidate takes
[writer packets](../indexwrite/README.md#replay) with the requested
entry first and existing entries after it. It returns the new packets.
