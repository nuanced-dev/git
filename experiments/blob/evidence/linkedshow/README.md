# M199 · Read staged file contents in linked worktrees

[Watch the walkthrough](demo.mp4) or inspect the [Git comparisons](checked.log) and [test](../../linkedshow/test.py).

Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 created two disposable linked worktrees from public experiments snapshots. Git staged a decoder edit in review. A second edit brought the working file to 11,305 bytes. Four successful `git show :path` calls matched the candidate byte for byte.

| Worktree | Staged path | Bytes |
| --- | --- | ---: |
| review | blob/trees/src/lib.rt | 11,289 |
| prior | blob/trees/src/lib.rt | 11,268 |
| review | blob/trees/main.rs | 856 |
| review | blob/recursivetree/main.rs | 1,527 |

Both programs refused the last path in prior, where it was absent. The candidate refused a missing object and a different well-formed blob stored under the expected ID without printing bytes. The three indexes and the working edit stayed unchanged.

## Proof and limits

The [kernel](../../linkedshow/src/lib.rt) proves acceptance exactly for a [single supplied row](../../linkedshow/specs/Lib.antt) with mode 100644, the supplied 40-byte ID, stage zero, the requested raw path and a final NUL. It rejected a wrong path, ID, stage, missing terminator and repeated row. The [negative control](negative.log) failed verification when it ignored the requested path.

The [adapter](../../linkedshow/cli.py) locates a unique row in the [linked listing](../linkedstage/README.md), checks it, reads the selected [loose blob](../largeblob/README.md) and compares the listing again. The host supplies the row and ID, chooses the index and shared object directory, performs I/O, hashing and decompression, and connects the checked programs. These steps, stable private storage and the toolchain remain trusted. This inherits M198’s sibling layout and v2 index restrictions. It accepts one literal repository-relative path without colons, a loose SHA-1 blob up to 99,999 bytes and no filters.

Five executables matched their full verdicts, 91 source hash checks passed and the [upstream Git tests](upstream.log) passed 30 cases.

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
COPYFILE_DISABLE=1 tar cf - loosepath directref headref currentbranch linkedbranch showfile oidcodec indexheader indexentry indexrecords bigstage linkedstage largeblob treepath frames unframe looseread linkedshow |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedshow/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedshow/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t7007-show.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
