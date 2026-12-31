# M200 · Export the staged decoder package from linked worktrees

[Watch the walkthrough](demo.mp4) or inspect the [Git comparisons](checked.log) and [test](../../linkedcheckout/test.py).

Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 created two disposable linked worktrees at adjacent public experiments snapshots. The test feeds the same 14 NUL-terminated names to `checkout-index --prefix=out/ -z --stdin` in both. Git writes its reference export under a separate prefix. The comparison covers relative filenames and complete contents, excluding permissions and timestamps.

## Proof and limits

The [kernel](../../linkedcheckout/src/lib.rt) checks the [exact stage-zero row](../linkedshow/README.md) and [checkout request](../dircheckout/README.md) against the same path. Its [contract](../../linkedcheckout/specs/Lib.antt) requires exact destination and data buffer sizes. Success yields the path under out/ and the supplied body byte for byte. Omitting the staged-row check [failed verification](negative.log).

The [adapter](../../linkedcheckout/cli.py) uses the [linked listing](../linkedstage/README.md), reads loose blobs by the selected IDs, prepares every output and compares the listing again before creating files. The host binds IDs to bodies, handles input framing, hashing and decompression, and performs filesystem operations. The proof covers each request individually. It assumes the toolchain and stable private storage. An I/O error during writing can leave a partial export.

The profile requires the M198 sibling layout, regular stage-zero files in a bounded SHA-1 v2 index and a fresh output directory. It accepts up to 128 distinct literal paths and blob bodies up to 99,999 bytes without filters.

## Observed results

Both 14-file exports matched Git. Review exported 46,256 bytes with the staged 11,289-byte decoder. Prior exported 46,235 bytes with the original 11,268-byte decoder. All three indexes stayed unchanged, as did the 11,305-byte working copy.

Missing terminators, duplicate or absent names, a traversal request and mismatched stage rows were refused. A missing final blob left no output directory. A second export to an existing destination preserved every file.

All five executables matched their verdicts. All 109 source hashes matched. The [upstream Git tests](upstream.log) passed 22 cases and skipped two filesystem-specific cases.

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
COPYFILE_DISABLE=1 tar cf - loosepath directref headref currentbranch linkedbranch showfile oidcodec indexheader indexentry indexrecords bigstage linkedstage largeblob treepath frames unframe looseread linkedshow addfile largecheckout dircheckout linkedcheckout |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedcheckout/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedcheckout/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t2005-checkout-index-symlinks.sh t2006-checkout-index-basic.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
