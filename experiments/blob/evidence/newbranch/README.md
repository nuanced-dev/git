# M227 · Create a local branch at HEAD and attach it in a new worktree

[Reviewed walkthrough](demo.mp4) · [Comparison log](checked.log) · [Test](../../newbranch/test.py) · [Upstream tests](upstream.log)

The [adapter](../../newbranch/cli.py) runs `branch verified-git HEAD` with Git off PATH. M225 then attaches the new branch in an empty sibling and M202 resolves its HEAD. The test uses two disposable copies of a primary repository built by pinned Git from public experiments snapshots. Git performs the same commands independently in the reference copy.

## Proof boundary

The [contract](../../newbranch/specs/Lib.antt) and [kernel](../../newbranch/src/lib.rt) require an attached HEAD naming the supplied source branch, a canonical loose reference, a distinct valid target name and exact equality between the proposed bytes and the source record. Removing the final equality check left the intended [return goal](negative.log) open.

The host derives paths and reads the source, checks the loose object type and digest, creates the target lock exclusively and rechecks the inputs. It installs the checked bytes by hard link only at a missing destination. Filesystem operations, process wiring, hashing and compression remain trusted. The profile assumes stable private directories, simple names, valid loose SHA-1 commits, default branch configuration, no reflogs and no concurrent writers. It excludes packed refs, detached starts, hooks and crash recovery.

## Observed results

The 41-byte ref and complete show-ref output matched Git. The worktree listing matched after normalizing the two temporary roots, and both checkouts resolved the same commit. The primary HEAD, main branch and index remained unchanged. The candidate refused repeated creation, held locks, a symlink destination, malformed names, missing or detached HEAD, a tree in place of a commit and an incorrect proposed revision.

All four executables matched their verdicts byte for byte. The comparison log records 78 SHA-256 hashes. The two upstream Git scripts passed 209 tests with no skips.

## Replay

Use a disposable container prepared with [setup.sh](../../setup.sh) and [reference.sh](../../reference.sh). Run from the repository root with BOX set to the container name. The pack includes the two selected subtrees and their descendants only. On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
old=$(git rev-parse 85681139c748fa499b67e1d0273e31069a5d17de:experiments)
new=$(git rev-parse 2154dd44cabd8ca9b85c73841a7daae99fd03c9a:experiments)
test "$old" = a63b22ed16404665f01c5fb49c7b5c1249312f4c
test "$new" = d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983
pack=$(mktemp)
printf '%s\n' "$old" "$new" | git pack-objects --stdout --revs >"$pack"
cd experiments/blob
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$BOX" tar xf -
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread directref headref currentbranch linkedbranch linkedstage linkedhead linkedattach newbranch |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/newbranch/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/newbranch/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t3200-branch.sh t2407-worktree-heads.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
