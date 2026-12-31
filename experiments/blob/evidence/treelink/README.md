# Milestone 16 · one raw tree name

Given a loose tree and one byte string, return the referenced object ID
only if that exact name occurs in the validated tree and the host can read
the target with the declared type. This is the single directory step needed
after [commit selection](../commitlink/README.md).

The [specification](../../treelink/specs/Lib.antt) separates absence from
exact selection. A successful search must recover the matching directory
bit and all 20 ID bytes. Failure on a canonical tree with sufficient space
must imply absence. Reject malformed trees even if the first entry matches.
Use the entire [tree profile](../tree-codec/README.md), including raw name
uniqueness across file and directory modes. No path splitting, wildcard
expansion, normalization or working tree access.

## Proof and trust boundary

The [total kernel](../../treelink/src/lib.rt) checks the source tag and
decodes the entire body before searching. On a canonical tree, failure
is equivalent to absence. Success gives the exact matching mode bit
and ID. The selector takes any key and space for decoded entries.
The driver supplies 357 slots because even a directory needs at least
28 bytes, and supplies the required 9,999 bytes of scratch.

The [first attempt](build.log) lacked a decreasing measure and the bridge
from byte comparison to equality. The [accepted build](second.log) adds
both. The [negative control](negative.log) inverts the directory bit,
breaking the exact selection obligation. The [restored run](checked.log)
includes input hashes and compares both tested copies to full O3 verdicts
with fallback disabled.

We trust the model, Rattle and compiler, packet handling, OS argument
encoding and the [adapter](../../treelink/resolve.py). The [loose reader](../looseread/README.md)
uses trusted file access, decompression and SHA-1 computation. The host
checks target existence, digest and frame type. Target body grammar,
snapshot consistency, packs, traversal and safe checkout are outside scope.

## Compatibility

All 37 package hashes matched the checkout. The [test](../../treelink/test.py)
compared a temporary SHA-1 repository with compiled Git at
`dec13ab65fd1479d0d70a320aeac692fd289dcf2`. The raw `ls-tree -z` listing
matched the fixture. All nine IDs matched `rev-parse --verify`, including
a directory between two files, a non-UTF-8 byte and a 255-byte name.
Four absent names gave empty output with Git exit 128 and adapter exit 2.
The last of 344 entries matched at 9,999 bytes.

The adapter rejected the over-cap body, seven malformed or excluded trees,
five unsupported requests and four broken targets. Five direct packet
tests also failed as intended. These restrictions include valid Git
features such as executable mode. [Upstream t3103](upstream.log) passed
all ten tests on Git itself. [Watch the 24-second recap](demo.mp4).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar. For the upstream suite use the
[separate test helper build](../commit-codec/README.md#replay).

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread trees treelink |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/treelink/check.sh negative
docker exec "$box" bash /rt/rattle/treelink/check.sh
grep -E '^[0-9a-f]{64}  (blob|frames|unframe|loosepath|looseread|trees|treelink)/' evidence/treelink/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Run `GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh` in the
compiled Git test directory. For manual use reproduce the layout of
[check.sh](../../treelink/check.sh) with both copied candidates. From
their common parent run
`python3 treelink/resolve.py OBJECT_DIRECTORY TREE_ID NAME`.
Success prints the full lowercase ID and LF. Lookup failures return 2
with empty stdout.
