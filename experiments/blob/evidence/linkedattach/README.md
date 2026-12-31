# M225 · Attach an existing branch to a new worktree

[Walkthrough](demo.mp4) · [Comparisons](checked.log) · [Test](../../linkedattach/test.py) · [Upstream tests](upstream.log)

The [adapter](../../linkedattach/cli.py) implements the existing-branch case of `worktree add --no-checkout review verified-git`. The command takes a simple sibling name relative to the primary repository’s parent. Git prepares loose branches at two public experiments snapshots in a disposable repository. The candidate registers each sibling with Git off PATH. The new directory contains only the .git pointer and has no index yet.

The [contract](../../linkedattach/specs/Lib.antt) and [kernel](../../linkedattach/src/lib.rt) combine M198’s absolute pointer, backlink and shared directory checks with M202’s symbolic HEAD and loose reference checks. Accepting a mismatched branch left the intended [proof goal](negative.log) open.

The host derives paths, enumerates the primary and sibling HEADs, checks branch availability and loose commit type and digest, then creates files exclusively. These steps, zlib and process wiring remain trusted. The profile assumes a stable private layout with primary named `repo`, simple names, valid loose SHA-1 commits, no ongoing operations, packed refs, reflogs or concurrent writers. An I/O failure can leave partial registration.

## Observed results

Both registrations matched pinned Git on four metadata files and the complete `worktree list --porcelain -z` output after normalizing temporary roots. M202 and Git resolved each HEAD identically. The primary HEAD, index and branch refs stayed unchanged. The adapter refused occupied branches and paths, a held branch lock, a rebase marker, symlinks, traversal, a missing ref and a tree in place of a commit. The executable rejected a wrong branch and eight altered fields.

The final run reused the three built executables after adding the held-lock test. All three matched their verdicts byte for byte. The log records 69 SHA-256 hashes. Three upstream Git scripts passed 276 tests with no skips.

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
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread directref headref currentbranch linkedbranch linkedstage linkedhead linkedattach |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedattach/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedattach/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2400-*sh t2402-*sh t2407-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
