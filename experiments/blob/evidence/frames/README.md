# Milestone 8 · framing loose objects

[Specification](../../frames/specs/Lib.antt)

Given a one-byte selector (0 for blob, 1 for tree, 2 for commit) and
0–9,999 opaque body bytes, return the ASCII type name, one space, the
shortest decimal body length, a NUL and all original bytes. The selector
is a test protocol byte. It never appears as a prefix in the stored frame.
Reject missing or unknown selectors and oversize bodies with status 2
and no output. Supply 10,009 scratch bytes and 10,011 output bytes.

Check the uncompressed bytes against Git loose objects before relying
on this interface for storage. Body validity belongs to a separate
layer. Empty trees and blobs are valid. Framing an empty commit still
has a defined result even though Git rejects it as a commit.

## Proof and review

[24-second demo](demo.mp4) · [Full build](build.log) ·
[Negative proof control](negative.log) · [Checked run](checked.log) ·
[Git tests](upstream.log)

The [total frame function](../../frames/src/lib.rt) calls the existing
[blob writer](../../src/lib.rt), discards exactly four bytes and copies
the remaining space, decimal digits, NUL and body after the selected
type. A commit needs two extra bytes compared with a blob. The
postconditions require exact bytes for every supported input and a
nonempty result if and only if the selector and length are supported.
An empty result signals rejection, distinct from framing an empty body.

The mathematical label table and the executable string literals are
specified separately. The [model](../../frames/specs/Lib.antt) reuses
the bounded decimal definition. Its hash lemma lifts exact byte equality
through any pure hash. The proof makes no claim about collisions. An
initial missing list constructor import prevented checking and was
corrected. Changing the tree label to blob preserves the length but
fails the label proof. After restoration, the [check](../../frames/check.sh)
compared the isolated test copy byte for byte with the optimized
[fallback-disabled](../../frames/BUILD.bazel) verdict. All eleven
listed package input digests matched the checkout.

The [differential harness](../../frames/test.py) constructs independent
expected frames, hashes the actual output with the standard SHA-1 library,
and compares Git's ID and the complete inflated loose object in a temporary
SHA-1 repository. It also reads validated bodies with Git cat-file.

- 12 comparisons used normal Git validation, including bodies from
  mktree and commit-tree and 9,999-byte trees and commits.
- 96 more compared the same 32 bodies across the three types, covering
  empty, binary, generated and decimal transitions through 9,999.
  Only these arbitrary tree and commit bodies used Git's literal mode.
  Git rejected an empty commit under ordinary validation.
- Six protocol errors returned status 2 and no bytes, including a
  10,000-byte body for each selector.
- Upstream t1007 passed 40 checks including stdin. Four expensive
  large-file cases were skipped. These exercise compiled Git itself.

Both builds of Git 2.98.0 used revision
`dec13ab65fd1479d0d70a320aeac692fd289dcf2`. The differential executable
digest is in the checked run. The separate upstream build with test
helpers had SHA-256
`6711062f64e4213185ecb60c0ebb1b45e8dccc2b636d94fc29c31d75a0e212f0`.

Trust the specification, Rattle checker, models, compiler and runtime,
including library contracts and adequate resources. The [stdin adapter](../../frames/main.rs),
I/O, allocation, hashing, compression, filesystem and Git remain outside
the proof. Tag objects are excluded. A framing success gives no evidence
about references, field grammar or repository validity.

## Replay

From `experiments/blob`, use a disposable Linux container prepared by
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
Add `--no-xattrs` to macOS tar. The negative check mutates only the
container copy and restores it on exit.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - frames | docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/frames/check.sh negative
docker exec "$box" bash /rt/rattle/frames/check.sh
grep -E '^[0-9a-f]{64}  (blob|frames)/' evidence/frames/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

For the upstream suite use the [separate Git build](../commit-codec/README.md#replay)
and substitute `t1007-hash-object.sh` for `t1100-commit-tree-options.sh`.
The video presents excerpts of the recorded output at six seconds per scene.
