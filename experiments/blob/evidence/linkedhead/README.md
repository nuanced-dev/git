# M202 · Resolve HEAD in a linked worktree

[Watch the walkthrough](demo.mp4) · [Checked build and Git comparisons](checked.log) · [Test](../../linkedhead/test.py)

The [adapter](../../linkedhead/cli.py) runs `rev-parse --verify HEAD` in either of two disposable linked worktrees. The [kernel](../../linkedhead/src/lib.rt) checks that the shared loose ref belongs to the branch named by symbolic HEAD, or that the detached line equals the supplied revision. The [specification](../../linkedhead/specs/Lib.antt) requires a canonical ID followed by LF on success and empty bytes on failure. The executable also checks the forward link, backlink and common directory using M198.

Four 41-byte outputs matched Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2`. The attached checkout followed a branch move to the previous public experiments snapshot while primary main stayed at the tip. The detached checkout resolved that parent directly. After switching it to an unborn branch, both commands returned 128 with empty stdout. Creating the ref restored resolution. Tests refused a stale detached ID, wrong branch, missing LF, forged links, invalid HEAD and a symlink.

The executable matched its full verdict. The log records 43 hashes. Removing detached equality left an open proof goal in the [negative control](negative.log). All 24 [upstream Git tests](upstream.log) passed against pinned Git.

The host supplies a stable private sibling layout, expected absolute paths, file reads, branch lookup, packet framing and process I/O. Only simple lowercase branch names with digits and hyphens and direct lowercase SHA-1 lines are supported. The adapter assumes loose refs and does not verify object existence or handle packed refs, chained symbolic refs or concurrent changes. Git creates the disposable history from public experiments subtrees and supplies the oracle. The candidate runs without Git on PATH.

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
COPYFILE_DISABLE=1 tar cf - loosepath directref headref currentbranch linkedbranch linkedstage linkedhead |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedhead/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedhead/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t1503-rev-parse-verify.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
