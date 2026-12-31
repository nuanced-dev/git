# Milestone 9 · reading uncompressed object frames

Accept exactly the [frames](../frames/README.md) for blobs, trees and
commits with 0–9,999 payload bytes. The type is lowercase, followed by
one space, the shortest decimal payload length, NUL and the opaque
payload. Recover the type and every byte. The CLI emits the selector
(0, 1 or 2 respectively) followed by the body. On failure it returns
status 2 and writes nothing. Tags are outside this profile.

The [projection](../../unframe/specs/Lib.antt) proposes fields even
on malformed inputs. Soundness requires that the encoder reproduce
the entire input. Completeness requires success for every supported
type and body without assuming any property of the projection.
Together these imply that distinct type and body pairs cannot serialize
to the same bytes.

## How the proof works

[Demo](demo.mp4) · [Rattle build](build.log) · [Proof control](negative.log) ·
[Binary digests and comparisons](checked.log) · [Upstream tests](upstream.log)

The [decoder](../../unframe/src/lib.rt) uses the first byte to guess
the type. After removing its proposed name, the remaining length includes
one space, a decimal length, NUL and the body. For one through four
digits the largest possible remaining lengths are 12, 103, 1,004 and
10,005. The resulting offset is a guess. At the gaps between ranges
and on malformed input, only a full comparison with the
[verified writer](../../frames/src/lib.rt) can authorize success.

- `round_trip` calls both executable functions for every allowed type
  and body. Its postconditions require success, the original selector
  and the unchanged body. The only other premises are capacity bounds.
- `decode` guarantees that on success the selector and length are
  supported and the canonical frame equals the complete input. It
  invokes the writer and checks the returned bytes. Discard the
  projected fields on failure.
- `injective` requires equal frames for two supported inputs and
  concludes equality of both selectors and both bodies. It makes
  no claim about hash collisions.

Supply 10,009 bytes of scratch space and 10,011 bytes for comparison.
The round-trip driver also uses a separate 10,011-byte frame buffer.
Rattle checked the total functions and the optimized target with
fallback disabled. Always accepting after the size check failed the
soundness obligation. The [check script](../../unframe/check.sh)
restored the source, rebuilt and matched both test copies to their
verdict files.

## Compatibility and limits

The [independent parser](../../unframe/test.py) splits at the first NUL,
matches a strict header grammar and checks the parsed length. It does
not use the decoder's length thresholds.

- Four objects matched compiled Git cat-file for both type and body,
  including a binary blob, empty and populated trees, and a commit.
- Another 48 frames covered 16 lengths for each type through 9,999
  bytes. Arbitrary tree and commit bodies used Git's literal mode.
  All 52 inflated objects re-encoded exactly.
- 36 malformed or excluded inputs returned status 2 with no output.
  Flipping each bit of three short fixtures gave 256 more comparisons.
  All 184 header flips in these fixtures were rejected. All 72 payload
  flips were returned exactly. A valid frame can contain changed data.
- Upstream t1006 exercised compiled Git and exited zero. It passed 422
  tests and reported its two known failures in batch-check with
  `%(rest)` (127 and 160). This decoder does not implement batch-check.
- All 18 recorded package input hashes matched the checkout. The
  template directory path in the log was redacted. Git created the
  temporary repository without templates. The demo excerpts these
  recorded results at six seconds per scene.

Trust the specification, Rattle checker, compiler, standard library
contracts, runtime and adequate resources. The [CLI](../../unframe/main.rs),
allocation, filesystem, decompression and Git are outside the proof.
The decoder checks neither object IDs nor body grammar. Reading a
canonical frame alone cannot detect a changed payload with the same
length. A storage reader must check the requested ID separately.

## Replay

From `experiments/blob`, use a disposable Linux container prepared
by [setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar. The mutation runs in the container.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - frames unframe |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/unframe/check.sh negative
docker exec "$box" bash /rt/rattle/unframe/check.sh
grep -E '^[0-9a-f]{64}  (blob|frames|unframe)/' evidence/unframe/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

For upstream t1006 use the [test helper build](../commit-codec/README.md#replay)
with `t1006-cat-file.sh` in place of `t1100-commit-tree-options.sh`.
Both builds use Git revision `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.
