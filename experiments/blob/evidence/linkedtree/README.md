# M203 · Resolve a linked worktree’s root tree

[Watch the walkthrough](demo.mp4) · [Build and comparisons](checked.log) · [Test](../../linkedtree/test.py)

Run `rev-parse --verify HEAD^{tree}` in the attached review worktree or its detached sibling. M202 resolves the worktree’s HEAD. The [kernel](../../linkedtree/src/lib.rt) decodes that line and passes its ID to the shared commit reader. The [contract](../../linkedtree/specs/Lib.antt) requires a canonical HEAD line, a matching loose commit and a valid tree ID for success. The output is that commit’s tree ID followed by LF. The [adapter](../../linkedtree/cli.py) also checks that the target exists and has tree type before printing.

Four 41-byte lines matched Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` on two public experiments snapshots. Moving the disposable shared branch changed the review root from `d7e2f97d` to `a63b22ed` while primary main kept its original root. An unborn branch returned 128 with empty stdout in both programs. Giving that branch a commit restored resolution. The adapter refused a substituted commit, missing or truncated tree, forged links, invalid HEAD and symlink.

All three executables matched their full verdicts. The build log records 83 hashes. Printing the commit ID in place of the root ID left the output theorem open in the [negative control](negative.log). All 41 [upstream tests](upstream.log) passed against pinned Git.

The trusted host provides a stable private sibling layout, path selection, file reads, SHA-1, zlib, packet framing, subprocess wiring and type dispatch. This profile uses M202 simple branches, loose refs and bounded loose objects up to 10,011 inflated bytes. It checks the root object’s frame and type without traversing its entries. Packed storage, symbolic chains and concurrent changes remain outside scope. Git constructs the disposable history and supplies the oracle. The candidate runs without Git on PATH.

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
COPYFILE_DISABLE=1 tar cf - loosepath directref headref currentbranch linkedbranch linkedstage linkedhead frames unframe looseread commits commitlink readhead linkedtree |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedtree/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedtree/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t1503-rev-parse-verify.sh t1511-rev-parse-caret.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
