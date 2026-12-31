# M211 · First-parent history in linked worktrees

[Walkthrough](demo.mp4) · [Build and comparisons](checked.log) · [Differential test](../../linkedancestor/test.py) · [Upstream tests](upstream.log)

The [adapter](../../linkedancestor/cli.py) implements `rev-parse --verify HEAD~N` for depths 0 through 31. M202 resolves a linked checkout’s attached or detached HEAD. The [kernel](../../linkedancestor/src/lib.rt) decodes that line and checks that the chain starts at the same ID. The [contract](../../linkedancestor/specs/Lib.antt) requires exactly N + 1 linked commits and matching loose object frames. Success returns the final ID and LF. The adapter checks HEAD again before printing.

## Results

All eight comparisons matched pinned Git. The attached checkout’s `HEAD~1` equaled the detached checkout’s tip. Walking beyond the root returned 128 with empty stdout in both. Moving the disposable review branch changed its ancestor while main stayed at the original tip. Stale tip, missing LF, substituted parent, incorrect depth and changed object bytes were refused.

All three executables matched their verdicts. The log records 98 SHA-256 hashes. All 24 upstream tests passed. An initial control run stopped on a missing brace. After correction the [negative control](negative.log) removed only the tip comparison and left the return theorem open.

## Scope

The host supplies the stable private sibling layout, loose shared SHA-1 store, simple branch names, filesystem observations, revision parsing, packet assembly, hashing, zlib and process wiring. The proof checks the supplied frames and digests. The test uses disposable commits over two public experiments trees and an empty root. Packed objects, concurrent changes and commits outside the bounded single-parent profile remain unsupported.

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
COPYFILE_DISABLE=1 tar cf - loosepath directref headref currentbranch linkedbranch linkedstage linkedhead frames unframe looseread commits commitlink showfile rebuild ancestor chaincheck linkedancestor |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedancestor/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedancestor/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t1503-rev-parse-verify.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
