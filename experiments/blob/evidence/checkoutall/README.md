# M68 · Export the staged tree

For `checkout-index --prefix=out/ --all`, require a valid M32 snapshot of at most 128 entries. Accept exactly one planned row per entry in index order, with its original raw object ID and the literal destination `out/` followed by the original path. Require M37 literal paths. Reject duplicates, directory conflicts, omissions, substitutions, extras and reordering.

The driver must read every staged blob and prepare every M67 output before creating anything. An empty index produces no output tree. Use private case-sensitive repositories with a fresh output root. Compare complete exports with Git, including shared directories, raw names and staged versus later edits. Challenge late corruption, existing output roots and a changed ID.

## Scope and trust

The [total checker](../../checkoutall/src/lib.rt) proves both directions of the [plan predicate](../../checkoutall/specs/Lib.antt) with 4,160 and 532,480 bytes of scratch space. It uses M32 for sorted, conflict-free entries and compares both lists through their ends. The [driver](../../checkoutall/export.py) obtains an M35 snapshot, reads each loose blob through M11 and prepares its exact destination and bytes with M67. The checker binds planned destinations to index IDs. The host remains responsible for associating those IDs with the bytes it reads and writes.

Assume a stable standalone SHA-1 repository with a supported v2 index, regular 100644 files and blobs up to 9,999 bytes. Use a private case-sensitive Linux directory without competing writers, filters or byte conversion. The driver creates private directories and exclusive files, reusing only directories it created and opening them without following symlinks. Output permissions are private. No overwrite, general prefix handling or crash recovery. Object and plan errors precede output. A later filesystem error can leave partial output. Packet transport, filesystem operations, hashing, decompression, compiler and proof rules remain trusted.

The [first invocation](staging.log) lacked the new package in the container. After copying it, the [optimized build](build.log) succeeded with fallback disabled. Ignoring ID equality [failed the proof](negative.log). The check restores the source. Pinned Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed [ten upstream tests](upstream.log) in t2005 and t2006 with two filesystem-specific skips.

## Results

The [isolated comparison](../../checkoutall/test.py) matched Git for empty, single-file and six-file indexes. The empty export created no directory. The mixed export included shared directories, repeated blob IDs, a raw name and the checker source. Index bytes and later edits stayed unchanged. An existing output directory and symlink survived. Corrupting the final blob left no output.

The checker accepted 128 planned entries and refused 11 invalid plans. The [fresh rerun](checked.log) matched four executable copies to their full verdicts. All 102 package input hashes matched, including 93 files from the public parent. The [reviewed 24-second demo](demo.mp4) shows the staged export, ID mutation and failure behavior.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexfile indexsnapshot frames unframe loosepath looseread indexencode indexsequence indexpaths oidcodec indexlookup addfile checkoutfile checkoutall |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/checkoutall/check.sh negative
docker exec "$box" bash /rt/rattle/checkoutall/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexfile|indexsnapshot|frames|unframe|loosepath|looseread|indexencode|indexsequence|indexpaths|oidcodec|indexlookup|addfile|checkoutfile|checkoutall)/' evidence/checkoutall/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh` in the test directory.
The [check script](../../checkoutall/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This creates private test repositories and exports staged files.
