# M224 · Create an empty detached worktree with checked metadata

[Walkthrough](demo.mp4) · [Comparisons](checked.log) · [Test](../../linkedcreate/test.py) · [Upstream tests](upstream.log)

The [adapter](../../linkedcreate/cli.py) registers detached siblings for the tip and parent of the public experiments snapshots. It runs with Git off PATH. Pinned Git sets up the primary repository and independently runs `worktree add --detach --no-checkout` in a copy. The adapter takes a simple sibling name and a full lowercase commit ID. It leaves the private index absent for a subsequent read-tree.

The [contract](../../linkedcreate/specs/Lib.antt) and [kernel](../../linkedcreate/src/lib.rt) use M198 to check the exact absolute pointer, backlink and `../..` line against host-supplied paths. The kernel emits the canonical detached HEAD line into a 41-byte buffer. Removing the link checks left the intended [return goal](negative.log) open. The host separately checks the loose object type and digest and writes the files.

The profile assumes a stable private sibling layout with a primary named `repo`, known valid loose SHA-1 commits, no reflogs and no concurrent writers. Path derivation, filesystem creation, zlib, hashing and process wiring remain trusted. Both destinations must be absent. An I/O failure after creation can leave partial metadata. The operation does not populate working files.

## Observed results

The [first comparison](first.log) exposed an empty administrative `refs` directory created by Git. The adapter now creates it and the test checks it explicitly. The rerun used the same three executables, each byte-identical to its verdict. The log records 69 SHA-256 hashes.

Both siblings matched Git on all four metadata files and the complete `worktree list --porcelain -z` output after replacing each temporary root with the same label. M202 and Git resolved both HEADs identically. The primary HEAD and index remained intact. Traversal, wrong object types, a missing object, occupied paths, a symlink, repeated creation and six altered input fields were refused. Three upstream scripts recorded 276 passes with no skips.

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
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread directref headref currentbranch linkedbranch linkedstage linkedhead linkedcreate |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedcreate/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedcreate/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2400-*sh t2402-*sh t2407-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
