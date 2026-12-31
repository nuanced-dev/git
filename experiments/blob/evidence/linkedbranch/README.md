# M197 · Read the current branch in a linked worktree

[Watch the walkthrough](demo.mp4) or inspect the [Git comparisons](checked.log) and [test](../../linkedbranch/test.py).

Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 created two linked worktrees without checkout in a disposable history of public experiments snapshots. The test compares the exact stdout of `git branch --show-current` in each worktree and checks that the primary repository stays on main.

## Proof and limits

The [kernel](../../linkedbranch/src/lib.rt) proves that its link check succeeds exactly when both files match the [specified byte strings](../../linkedbranch/specs/Lib.antt). The worktree marker must contain the gitdir prefix, expected administrative path and LF. The administrative gitdir file must contain the expected marker path and LF. The [driver](../../linkedbranch/main.rs) gates the [M196 HEAD decoder](../currentbranch/README.md) on that check.

The [adapter](../../linkedbranch/cli.py) trusts a stable private parent directory with a primary checkout named repo. It derives the administrative location from the worktree basename, without following paths supplied by the marker. It checks the common directory file separately. Both links must be absolute and each field is limited to 4,096 bytes. Relative links, administrative names with collision suffixes, chained refs and arbitrary layouts are outside this profile. M196's simple branch names and SHA-1 assumptions apply. Filesystem reads, path derivation, packet framing, driver control flow and the toolchain remain trusted.

The [first proof attempt](first.log) left equality and line reconstruction open. The [explicit proofs](../../linkedbranch/proofs/Lib.antt) use byte equality and list splitting lemmas. The [negative control](negative.log) omits the backlink check.

## Observed results

All four calls matched Git byte for byte. The review worktree printed verified-git followed by LF and later produced zero bytes when detached. The prior worktree started detached and printed new-topic followed by LF after switching to an unborn branch. Both worktrees retained their metadata during each call. The primary HEAD stayed on main.

The adapter refused a marker pointing at the other worktree, a forged backlink, an unexpected common directory, a tag reference in HEAD and a symlink marker without printing a branch. The executable matched the full verdict, all 30 source hash checks passed and the proof rejected the negative control. The [upstream Git tests](upstream.log) passed 52 cases and skipped one TTY case.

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
COPYFILE_DISABLE=1 tar cf - loosepath directref headref currentbranch linkedbranch |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedbranch/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedbranch/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t3203-branch-output.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
