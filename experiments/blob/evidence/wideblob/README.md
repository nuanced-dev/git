# M229 · Read every oversized blob in the experiments snapshot

[Walkthrough](demo.mp4) · [Test](../../wideblob/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../wideblob/cli.py) reads a literal tree-relative path using `--git-dir .git cat-file blob <tree>:<path>`. It reuses the existing readers for smaller objects. The public experiments snapshot contains 2,349 files. Of these, 153 have six-digit lengths and one has a seven-digit length. Together those 154 files account for 27,414,110 bytes. The largest is the tree codec demo at 1,512,975 bytes.

## Proof boundary

The [specification](../../wideblob/specs/Lib.antt) and [kernel](../../wideblob/src/lib.rt) cover bodies from 100,000 through 9,999,999 bytes. Each total verifier requires 41 scratch bytes. Acceptance is equivalent to the specified identity, size and exact canonical header checks. Success returns the entire suffix after the 12- or 13-byte header. Rejection returns an empty slice.

The [first mutation run](first.log) also exposed unproved scratch capacity goals in the binary. Allocating the fixed scratch slice inside the library discharged them. Replacing the millions digit with the hundred-thousands digit then broke only the intended [seven-digit proof](negative.log). All four executables matched their verdicts byte for byte. The run recorded 72 SHA-256 hashes.

The host supplies the path traversal, filesystem reads, SHA-1 digest, zlib inflation, dispatch and process wiring. The kernel compares the supplied digest with the requested ID. Recomputing it over the actual frame remains trusted. The adapter requires a stable loose store and one complete stream with at most 10,100,000 compressed bytes and 10,000,012 inflated bytes. The existing tree limits and 99,999-byte writer limit remain in effect.

## Observed results

The pinned Git scripts t1006 and t1007 recorded 462 passes, four expensive-test skips and two expected failures marked TODO for `--batch-check` with `%(rest)`. These scripts exercise Git itself. The differential test runs the candidate with Git off PATH and compares exit status and body bytes against Git.

All 154 oversized files matched pinned Git byte for byte across 27,414,110 bytes. Ten generated binary inputs matched through the 9,999,999-byte ceiling. The adapter refused 10,000,000 bytes. The verifiers rejected 33 malformed frames with recomputed IDs and six changes to the requested ID, path or digest. Seven loose-object failures, including trailing compressed bytes and an altered body, produced no partial output.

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
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread trees listtree oidcodec treepath largeblob wideblob |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/wideblob/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/wideblob/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t1006-cat-file.sh t1007-hash-object.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
