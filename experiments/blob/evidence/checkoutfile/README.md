# M67 · Export one staged file

Support `checkout-index --prefix=out/ -- path` from a private repository root. Given an M37 literal path of up to 16 components and the M47 staged regular blob of at most 9,999 bytes, produce exactly `out/` plus the raw path and exactly the supplied bytes. Reject invalid paths and oversize bodies. Use fresh private directories and exclusive file creation. Refuse any existing output root, including symlinks. Do not update the index or original worktree file.

Compare against Git in separate disposable repositories with different staged and worktree bytes. Include raw and nested names, empty files, parser source, invalid components, existing destinations and damaged or wrong-type objects. Challenge the prefix proof with a one-byte change.

## Scope and trust

The [specification](../../checkoutfile/specs/Lib.antt) uses M37’s literal byte paths. The [total kernel](../../checkoutfile/src/lib.rt) requires exact output sizes of four plus path length and body length. It proves both directions of acceptance and exact output bytes on success. [M47](../indexlookup/README.md) supplies the staged blob from a v2 index of up to 128 regular stage-zero entries in a standalone loose SHA-1 repository.

The [driver](../../checkoutfile/export.py) checks the path before lookup and checks the staged data before creating directories. It creates each directory under an open descriptor and uses exclusive file creation with no symlink following. Assume a stable private, case-sensitive Linux directory without competing writers, checkout filters or byte conversion. Private permissions are intentional. Comparison covers bytes and non-executable mode, not identical permission bits. Existing output roots, other prefixes and general checkout behavior are excluded. An I/O failure after creation may leave partial output. The host, filesystem, packet I/O, zlib, digest computation, compiler and Rattle rules remain trusted.

The [optimized build](build.log) disables fallback. Changing the prefix separator to a dot [failed the theorem](negative.log). The check restores the original source before testing. Pinned Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed [ten upstream tests](upstream.log) across t2005 and t2006. Two filesystem collision tests were skipped.

## Results

The [isolated comparison](../../checkoutfile/test.py) matched Git on five exports including this package’s source, an empty file, a non-UTF-8 name, literal brackets and 9,999 bytes at depth 16. The index and subsequent edits stayed unchanged. Five repeats failed without overwriting output. Existing symlink and regular file destinations survived. Twelve invalid inputs failed. An absent entry, missing blob, damaged blob and tree masquerading as a regular file left no output.

The [checked run](checked.log) compared four tested executables to their full verdicts. All 96 package input hashes matched, including 87 files from the public parent. The [reviewed 24-second demo](demo.mp4) shows staged source recovery and refusal cases.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexfile indexsnapshot frames unframe loosepath looseread indexencode indexsequence indexpaths oidcodec indexlookup addfile checkoutfile |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/checkoutfile/check.sh negative
docker exec "$box" bash /rt/rattle/checkoutfile/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexfile|indexsnapshot|frames|unframe|loosepath|looseread|indexencode|indexsequence|indexpaths|oidcodec|indexlookup|addfile|checkoutfile)/' evidence/checkoutfile/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh` in the test directory.
The [check script](../../checkoutfile/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This creates private test repositories and exports staged files.
