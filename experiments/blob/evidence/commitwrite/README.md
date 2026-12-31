# Milestone 14 · storing a loose commit

The [specification](../../commitwrite/specs/Lib.antt) requires a
full lowercase SHA-1 ID supplied by the host and a canonical body
in the [bounded commit language](../commit-codec/README.md).
Prepare the exact relative path and commit frame. If the object
already exists, its inflated bytes must match the complete frame.

Reading an accepted result with the matching digest must recover the
commit type and every body byte, including parent order and any final
newline. No object existence or graph validity assumption is needed
for this byte guarantee. Writing an object leaves refs and the index
alone.

## Checked boundary

[24-second demo](demo.mp4) · [Build](build.log) · [Proof control](negative.log) ·
[First test attempt](attempt.log) · [Checked run](checked.log) ·
[Git t1100](../commit-codec/upstream.log)

The [kernel](../../commitwrite/src/lib.rt) rejects oversize bodies,
gives the commit decoder an exact-length scratch slice and requires
its success before preparing a path and type-2 frame. The `prepare`
contract is an equivalence, so rejecting valid requests would also
violate it. Ignoring the decoder's result failed the proof. The
`round_trip` theorem calls the [loose reader](../looseread/README.md)
with a matching digest. The path buffers hold 41 bytes, scratch at
least 10,009 bytes and frame buffers at least 10,011 bytes.

The [binary](../../commitwrite/main.rs) uses the same protocol as the
[blob writer](../loosewrite/README.md). Its initial framing operation
does not authorize storage. The [host](../../loosewrite/write.py)
hashes those bytes, then requires successful preparation and compares
the result to the frame it hashed. A link at the final name succeeds
only if absent. For an existing destination the host supplies its
inflated bytes for a second preparation.

Trust the model, checker, compiler, standard library contracts, runtime,
resources, adapters, hashing, compression and filesystem. Use a trusted
private Linux object directory with cooperating writers. The proof does
not cover concurrent publication, crash behavior, identity semantics,
ancestry, reachability or Git's C code. A sync failure can be reported
after linking. Inspect the destination before retrying.

## Compatibility

In a temporary repository the [test harness](../../commitwrite/test.py)
used the three writers to store four blobs, four trees and four commits.
The root had two children and a merge joined them. Git read the merged
file by explicit ID and path. Its log showed all four commits, rev-list
found all 12 objects, and `fsck --strict --no-reflogs` accepted the
explicit merge tip. No branch or index was created. This is a check
of one reachable history. It is not a proof of graph validity.

The first run could not locate the git-refs helper required by fsck.
The retained traceback omits the temporary directory name. Setting
`GIT_EXEC_PATH=/git` selected helpers from the pinned build and the
same assertions passed on rerun.

Two additional commits exercised reversed parent order and a 9,999-byte
body with no final LF. For all six, the IDs, parent lists and bodies
matched Git. The loose reader returned the exact bytes. A Git-created
commit was reused in place. Eleven malformed or excluded inputs left
the directory listing unchanged. Git accepts three-parent commits
outside this profile. A separate same-length conflict remained unchanged.

The [check script](../../commitwrite/check.sh) compared all four
optimized executables to their verdict files before running the tests.
All 51 package input hashes matched the checkout. Upstream t1100
passed all five checks on compiled Git and its output matched the
linked log. The demo presents recorded output at six seconds per scene.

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
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread loosewrite trees treewrite commits commitwrite |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/commitwrite/check.sh negative
docker exec "$box" bash /rt/rattle/commitwrite/check.sh
grep -E '^[0-9a-f]{64}  (blob|frames|unframe|loosepath|looseread|loosewrite|trees|treewrite|commits|commitwrite)/' evidence/commitwrite/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

For manual use, reproduce the temporary directory layout from the check
script, including the copy of `loosewrite/write.py` next to the checked
commit writer. From the common parent run
`python3 commitwrite/write.py OBJECT_DIRECTORY < commit-body`.
Success prints the full ID and LF. Validation failures return 2
with empty stdout.
