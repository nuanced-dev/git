# M204 · Read a committed file in a linked worktree

[Watch the walkthrough](demo.mp4) · [Build and comparisons](checked.log) · [Test](../../linkedpath/test.py)

The [adapter](../../linkedpath/cli.py) accepts `show HEAD:blob/trees/src/lib.rt` in a disposable linked checkout. M203 resolves the linked root. The [kernel](../../linkedpath/src/lib.rt) accepts a traversal request exactly when the root line is canonical and the request contains its 40-byte ID, a colon and the complete supplied path. The [specification](../../linkedpath/specs/Lib.antt) includes the path length. M141 walks the tree components and M142 reads the final blob.

The host supplies a stable private sibling layout, argument parsing, loose ref and object reads, SHA-1, zlib, packet framing, traversal and process wiring. The proof relates the supplied bytes. The host passes the checked request to the walker and selects the shared object store. This profile covers simple branches or detached HEAD, regular files, at most 16 literal components of 1–255 bytes each, bounded loose trees and blobs up to 99,999 bytes. Packed storage, filters and concurrent writes remain outside scope. Git builds disposable history from public experiments snapshots and supplies the oracle. The candidate runs without Git on PATH.

Seven comparisons matched Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2`. Both worktrees returned the 11,268-byte decoder. Staging an 11,279-byte edit and extending it to 11,290 working bytes left the committed result intact. The newer snapshot returned 1,527 bytes for `blob/recursivetree/main.rs`. The older snapshot and the review branch after it moved to the parent both returned 128 with empty stdout for that file. The primary HEAD, review index and working edits stayed intact.

All six executables matched their verdicts. The log contains 126 hashes. Tests rejected the wrong root, separator, final path byte and a truncated shared blob. The [negative control](negative.log) left the proof open when the root comparison was removed. All 30 [upstream Git tests](upstream.log) passed against pinned Git.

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
COPYFILE_DISABLE=1 tar cf - loosepath directref headref currentbranch linkedbranch linkedstage linkedhead frames unframe looseread commits commitlink readhead linkedtree trees listtree oidcodec treepath largeblob linkedpath |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedpath/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedpath/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t7007-show.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
