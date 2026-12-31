# Milestone 13 · storing a loose tree

Given a Git tree body, its supplied full lowercase SHA-1 ID and an
optional previously stored frame, prepare the exact relative path
and tree frame. The [specification](../../treewrite/specs/Lib.antt)
requires that the decoded entries satisfy the [bounded tree profile](../tree-codec/README.md),
are ordered and have distinct raw names across all pairs, and reproduce
the original bytes. An existing inflated frame must match exactly.

This step connects the tree decoder to loose object storage. The writer
does not sort or repair input. It does not check referenced objects,
enforce checkout safety or prove repository validity.

## What the proof covers

[Demo](demo.mp4) · [Build](build.log) · [Proof control](negative.log) ·
[Executable and source hashes](checked.log) · [Upstream t1010](upstream.log)

The [Rattle kernel](../../treewrite/src/lib.rt) calls the actual
tree decoder before preparing the path and frame. Its total `prepare`
function succeeds exactly on the specified domain for the supplied
entry capacity. On success it produces the canonical relative path
and type-1 tree frame. `round_trip` then calls the milestone 11
verifier with a matching digest and proves success, tree type and
exact body recovery. Ignoring the decoder's return flag failed the
acceptance obligation.

The [driver](../../treewrite/main.rs) allocates 357 entry slots.
Every supported record needs at least 28 bytes, including its
nonempty name, so this covers every body through 9,999 bytes.
The path buffers each hold 41 bytes. Scratch requires at least
10,009 bytes and each frame buffer at least 10,011. The initial
framing operation for hashing accepts opaque bytes. Only a successful
preparation authorizes the host to attempt storage.

The [milestone 12 adapter](../../loosewrite/write.py) runs unchanged
beside the tree binary. It hashes the frame with hashlib, compares
the prepared frame with the one it hashed and attempts to link a new
file without replacement. On conflict it supplies the actual inflated
frame for a second preparation. The [host limitations](../loosewrite/README.md)
still apply. Use a trusted private object directory on Linux. Trust
the specification, checker, compiler, library contracts, runtime,
resources, byte adapters, SHA-1 library, compression and filesystem.
The proof makes no claim about crash recovery or filesystem races.

## Compatibility

The [test harness](../../treewrite/test.py) wrote two blobs with
milestone 12 and five trees with this writer in a temporary repository.
Git and the loose reader recovered the bytes of the empty tree, a
child, its parent, a binary-name tree and a 312-entry 9,999-byte tree.
All five IDs matched Git hash-object and a Git ls-tree to mktree
round trip. The recursive listing placed file `a.c` before `a/file`.
A Git-created tree was reused in place. A conflicting same-length
tree remained unchanged.

Eleven rejected bodies left the directory listing unchanged, including
a distant file/directory name collision, a directory inversion and a
10,000-byte tree. Git accepts executable mode and can reorder mktree
input. The bounded writer requires already ordered bodies with modes
100644 or 40000.

All nine upstream t1010 checks passed on compiled Git. The isolated
tree writer, blob writer and loose reader matched their optimized
verdicts byte for byte. All 41 recorded package inputs matched the
checkout. The demo excerpts recorded results at six seconds per scene.

## Replay

From `experiments/blob`, use [setup.sh](../../setup.sh) and
[reference.sh](../../reference.sh) with a disposable Linux container.
On macOS add `--no-xattrs` to tar. For upstream tests follow the
[test helper build](../commit-codec/README.md#replay) with
`t1010-mktree.sh` in place of `t1100-commit-tree-options.sh`.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread loosewrite trees treewrite |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/treewrite/check.sh negative
docker exec "$box" bash /rt/rattle/treewrite/check.sh
grep -E '^[0-9a-f]{64}  (blob|frames|unframe|loosepath|looseread|loosewrite|trees|treewrite)/' evidence/treewrite/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

For manual use, reproduce the sibling directory layout in
[check.sh](../../treewrite/check.sh). Copy `loosewrite/write.py` into
the temporary tree writer directory beside its checked `candidate`.
Run `python3 treewrite/write.py OBJECT_DIRECTORY < tree-body` there
from the common parent. Success prints the full ID and LF.
Validation failures return 2 with empty stdout.
