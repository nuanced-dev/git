# Milestone 11 · reading a loose object by ID

Given a trusted object directory and a full lowercase SHA-1 ID, read
one loose blob, tree or commit. Return its type and unchanged body.
Reject a mismatched ID, a noncanonical path or frame, and bodies over
9,999 bytes. Never emit partial object data on validation failure.

The [specification](../../looseread/specs/Lib.antt) separates two checks.
The requested name must be valid, the relative path must be exactly its
loose path, and the supplied digest must equal the request. The inflated
bytes must be exactly a supported frame. The theorem must also establish
success for every supported writer output with matching path and digest.

The host supplies the actual path, inflated bytes and digest. This split
matters because changing a payload without changing its length preserves
the frame grammar. The host must hash the entire inflated frame.

## What is checked

[24-second demo](demo.mp4) · [Build](build.log) · [Mutation](negative.log) ·
[Verdict, digests and tests](checked.log) · [Upstream t1006](../unframe/upstream.log)

The [kernel](../../looseread/src/lib.rt) composes the
[path encoder](../loosepath/README.md) with the
[frame decoder](../unframe/README.md). Its total `verify` function
requires a 41-byte path buffer, at least 10,009 bytes of scratch and
at least 10,011 bytes for re-encoding. On success all three identity
checks hold and the returned type and body reproduce the entire input
frame. On failure ignore the returned fields.

The `recover` theorem calls the actual path and frame writers for
every valid ID, supported type and bounded body. Supplying that ID
as the matching digest guarantees success and exact type and body
recovery. This isolates the digest equality condition. It does not
establish that any chosen ID is the hash of a given body. Removing
the digest comparison broke the proof. After restoring the source,
[the check](../../looseread/check.sh) matched the isolated executable
to its optimized verdict byte for byte. All 25 package input hashes
matched the checkout.

The [host adapter](../../looseread/read.py) first obtains a validated
path from the [binary](../../looseread/main.rs). It opens each component
relative to the parent descriptor without following symlinks, checks
for a regular file and reads at most 65,537 compressed bytes to enforce
a 65,536-byte limit. It accepts one complete zlib stream without trailing
data, with at most 10,011 inflated bytes. It computes SHA-1 with hashlib
on those bytes, then sends them to the kernel alongside the request,
relative path and computed digest. It never invokes Git.

Trust the specification, Rattle models, compiler, library contracts,
runtime and adequate resources. The proof does not cover the adapters,
filesystem, concurrency, decompression or hash computation. Use a trusted
object directory and trusted binaries. Matching digests do not establish
collision freedom. This reader checks frame syntax only. It does not
validate commit or tree fields, resolve references, follow alternates,
handle packs or read tag objects.

## Compatibility

The [tests](../../looseread/test.py) compared type and raw body with
compiled Git for nine blobs, two trees and three commits, including a
merge. All 28 comparisons matched. The host rejected a changed payload
under its original name, missing or invalid requests, mismatched type,
five correctly named unsupported frames, seven bad compressed inputs,
two symlinks and a FIFO. Direct kernel tests separately varied the
request, path, digest and frame. These rejection rules describe this
profile, not Git's error reporting.

The upstream SHA-1 t1006 rerun exited zero and reproduced the linked
log after trimming trailing whitespace. Compiled Git passed 422 tests
and reported its two known batch-check failures. The video presents
excerpts of the verification output at six seconds per scene.

## Replay

Use a disposable Linux container with [setup.sh](../../setup.sh)
and [reference.sh](../../reference.sh) from `experiments/blob`.
Add `--no-xattrs` to tar on macOS. The upstream test build is described
[in milestone 7](../commit-codec/README.md#replay). Substitute
`t1006-cat-file.sh` for `t1100-commit-tree-options.sh`.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/looseread/check.sh negative
docker exec "$box" bash /rt/rattle/looseread/check.sh
grep -E '^[0-9a-f]{64}  (blob|frames|unframe|loosepath|looseread)/' evidence/looseread/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

To read from a test repository inside the container, copy `read.py`
and `bazel-bin/looseread/candidate` into the same temporary directory
and run `python3 read.py OBJECT_DIRECTORY -t FULL_ID` from there.
Replace `-t` with the exact type (`blob`, `tree` or `commit`) for
raw body bytes. Object validation failures return 2 and empty stdout.
