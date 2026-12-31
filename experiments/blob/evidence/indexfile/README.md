# Milestone 26 · index extensions and trailer

Accept a SHA-1 index of at most 1 MiB with a [supported version 2 record
sequence](../indexrecords/README.md), zero to sixteen optional extensions
and a 20-byte trailer equal to the supplied digest of all preceding bytes.
The [specification](../../indexfile/specs/Lib.antt) follows Git's
[index format](../../../../Documentation/gitformat-index.adoc).
Require uppercase ASCII at the start of each four-byte signature and a
complete payload of the declared big-endian size. Treat payloads as opaque.

Prove both directions of acceptance, the exact count and the content slice
before the trailer. The host reads the file and computes SHA-1. No proof
of digest computation, extension internals or repository consistency.

## Proof and trust boundary

The [total parser](../../indexfile/src/lib.rt) checks the trailer, then
validates the declared entries on the content slice. Each optional frame
must fit before recursion consumes its payload. Only an empty suffix
succeeds at depth zero. The [full build](build.log) proves exact
acceptance, count and content. Inverting trailer equality
[failed the proof](negative.log).

The [host](../../indexfile/verify.py) opens a regular index without
following symlinks, reads at most one byte past the limit and computes
the supplied digest with Python hashlib. Trust includes that computation,
the filesystem, model, compiler, proof tools and drivers. Assume a stable
standalone SHA-1 repository. This profile requires a matching checksum
even if Git is configured to omit it. Optional payload semantics, including
cache-tree accuracy, remain unchecked. Bytes after the declared entries
are interpreted only as extension frames.

## Compatibility

The [restored run](checked.log) matched the tested executable to its
O3 verdict and 32 package input hashes to the checkout. The [test](../../indexfile/test.py)
compared five counts against `ls-files -z` from compiled Git
`dec13ab65fd1479d0d70a320aeac692fd289dcf2` in a temporary repository.
Every content byte matched. Cases included an empty index, 128 staged
entries, a refreshed cache tree, no extensions and an unknown optional
extension. Both readers rejected an unknown mandatory extension
(Git exit 128, adapter exit 2).

Boundary checks included 16 versus 17 extensions and 1 MiB versus one
byte more. Eight malformed suffixes and two count mismatches failed with
fresh checksums. Changed content, incorrect digests, truncated files, a
symlink and a FIFO were rejected. [Upstream t0090](upstream.log) passed
all 24 tests on Git. [Watch the 24-second recap](demo.mp4).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexfile |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/indexfile/check.sh negative
docker exec "$box" bash /rt/rattle/indexfile/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexfile)/' evidence/indexfile/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t0090-cache-tree.sh` in the test directory.
From the copied test directory run `python3 verify.py GIT_DIRECTORY`.
The host prints the declared count with LF or exits 2 with empty stdout.
The candidate reads a 20-byte supplied digest followed by the complete
index file and returns the big-endian count followed by the original
content without the trailer.
