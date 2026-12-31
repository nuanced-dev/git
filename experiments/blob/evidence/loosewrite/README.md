# Milestone 12 · storing a loose blob

[Specification](../../loosewrite/specs/Lib.antt)

Given a body of 0–9,999 bytes and the supplied lowercase SHA-1 ID of
its complete blob frame, produce that exact frame and relative path.
If a file already exists, accept only an identical inflated frame.
An equal ID or equal length alone cannot authorize reuse. Prove that
the loose reader recovers the original blob from accepted output
when supplied the matching digest.

The host computes the digest, compresses the frame and publishes the
file without replacing an existing entry. Only use a trusted, private
object directory with cooperating writers. This experiment writes
loose blobs only. It never updates refs or the index.

## Checked boundary

[Demo](demo.mp4) · [Full build](build.log) · [Proof control](negative.log) ·
[Checked run](checked.log) · [Upstream Git results](../frames/upstream.log)

The [Rattle kernel](../../loosewrite/src/lib.rt) proves that `prepare`
succeeds exactly for a valid supplied name, bounded body and either
an absent file or byte-identical prior frame. Its output is the path
from milestone 10 and the canonical blob frame from milestone 8.
The `round_trip` theorem calls the actual preparation function and
[milestone 11 verifier](../looseread/README.md) with a matching digest.
It proves success, blob type and recovery of the original payload.
The path buffers hold 41 bytes, scratch at least 10,009 bytes and each
frame buffer at least 10,011 bytes. Results on failure must be ignored.

Changing the existing-object check to compare lengths alone failed
the acceptance proof. After restoration the [check](../../loosewrite/check.sh)
compared both optimized test executables byte for byte to their verdicts.

## What the host does

The [Python writer](../../loosewrite/write.py) hashes the kernel's
frame with hashlib, passes the digest to the kernel and compares the
returned frame with the bytes it hashed. It creates a temporary file
exclusively in the fanout directory, writes and syncs the compressed
frame, and tries to hard-link it at the final name. This link operation
cannot replace an existing file. The temporary name is removed in a
finally block. An occupied destination triggers a bounded load through
the reader's adapter and a second kernel call to check exact reuse.

Retries can create and compress a temporary candidate. They leave the
existing file's contents, inode and modification time alone. This is
the sense in which a Git-created file is reused without recompression.
The existing file must fit the reader's 65,536-byte compressed limit
and contain exactly one complete zlib stream.

Trust the specification, Rattle models, compiler, standard library
contracts, runtime, resources, [binary protocol](../../loosewrite/main.rs),
Python adapters, SHA-1 library, zlib and filesystem. The proof does
not establish durability or concurrent filesystem behavior. Use Linux
with hard links and directory sync support. No hostile directory
changes, shared repository permissions or crash cleanup are modeled.
An interruption can leave a temporary name. A sync error after linking
can report failure even if the destination exists. Inspect it before
retrying. No claim about hash collision resistance is required.

## Compatibility

The [tests](../../loosewrite/test.py) use an isolated temporary
repository. All 12 IDs matched compiled Git, including empty, binary,
decimal boundaries and 9,999 bytes. Both Git and the milestone 11 reader
recovered every payload. Repeating the writes preserved the destination
files. Two Git-created files with compression level zero stayed unchanged.
Eight concurrent calls for the same new body left one readable object
and no temporary names.

The adapter rejected 10,000 bytes, malformed compression, a same-length
conflict, trailing bytes, both symlink positions and a FIFO. The three
conflicting regular files stayed unchanged. Six direct rejection cases
covered malformed input, invalid IDs, conflicts and size. All 31 recorded
package input hashes matched the checkout.

Git revision `dec13ab65fd1479d0d70a320aeac692fd289dcf2` ran upstream
t1007 again. Its output matched the linked log after trimming trailing
whitespace, with 40 passes and four expensive skips. The demo excerpts
the recorded results at six seconds per scene.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar. For t1007 use the separate
[test helper build](../commit-codec/README.md#replay) with
`t1007-hash-object.sh` in place of `t1100-commit-tree-options.sh`.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread loosewrite |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/loosewrite/check.sh negative
docker exec "$box" bash /rt/rattle/loosewrite/check.sh
grep -E '^[0-9a-f]{64}  (blob|frames|unframe|loosepath|looseread|loosewrite)/' evidence/loosewrite/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

To try a write in the container, use sibling `looseread` and
`loosewrite` directories with the Python adapters and respective
checked binaries named `candidate`, as in the check script.
Run `python3 loosewrite/write.py OBJECT_DIRECTORY < payload` with
an existing private test object directory. Success prints the full
ID and LF. Validation failures return 2 with no stdout.
