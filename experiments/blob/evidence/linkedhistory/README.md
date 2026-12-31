# M212 · Read a historical file in a linked checkout

[Walkthrough](demo.mp4) · [Build and comparisons](checked.log) · [Test](../../linkedhistory/test.py) · [Upstream tests](upstream.log)

The [adapter](../../linkedhistory/cli.py) implements `show HEAD~N:path` for a literal regular file. It resolves linked HEAD and supplies the same loose commit chain to M211 and the new [kernel](../../linkedhistory/src/lib.rt). The [contract](../../linkedhistory/specs/Lib.antt) requires the selected revision line to equal the last ID in the validated chain plus LF. M203 checks the supplied commit frame against that ID and returns its root tree line. The executable uses the final frame for this step. M204 checks the root and literal path request before tree traversal and blob reading. HEAD is checked again before output.

## Observed results

All nine comparisons matched Git. The review checkout returned 21,318 bytes for `HEAD~0:site/build.mjs` and 21,207 for its parent. The latter matched the detached checkout’s tip. The newer 1,527-byte source file was absent at the parent. Missing files and excessive depth returned 128 with empty stdout. A disposable branch move changed the tip lookup while preserving main, the staged edit and the working edit.

All seven executable comparisons and 42 upstream tests passed. The build log records 158 SHA-256 hashes. The kernel refused a different revision, a malformed line and a changed commit. The [negative control](negative.log) removed the revision comparison and left the return theorem open.

## Trust and scope

The host supplies stable private sibling paths, filesystem observations, argument and packet handling, process wiring, SHA-1 and zlib. Tests use disposable commits over two public experiments trees and an empty root. The profile covers loose SHA-1 objects, simple branches or detached HEAD, bounded single-parent commits, depths 0–31 and at most 16 literal path components. Packed storage, merges and concurrent updates remain outside this profile.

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
COPYFILE_DISABLE=1 tar cf - loosepath directref headref currentbranch linkedbranch linkedstage linkedhead frames unframe looseread commits commitlink showfile rebuild ancestor chaincheck linkedancestor readhead linkedtree trees listtree oidcodec treepath largeblob linkedpath linkedhistory |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedhistory/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedhistory/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t7007-show.sh t1503-rev-parse-verify.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
