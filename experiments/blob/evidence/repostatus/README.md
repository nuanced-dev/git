# Tracked repository status

For up to 256 strictly ordered tracked paths, require valid porcelain v1
status pairs and paths even for clean entries. Omit only clean entries.
Concatenate all remaining XY, space, path and NUL rows in unsigned byte order.

Resolve HEAD, merge its tree paths with the index and classify every path
before emitting output. Compare the entire stream against Git with untracked
files hidden and renames disabled. Exercise simultaneous changes, clean and
empty snapshots, raw names, late errors and an independent oracle index.

## Scope and trust

Run `python3 /path/to/repostatus/status.py status --porcelain=v1 -z -uno --no-renames`
from the repository root using the sibling layout below. Use a stable private
SHA-1 repository with a supported attached or detached HEAD, loose objects,
an existing v2 index and regular 100644 files. [M52](../trackedpaths/README.md)
limits each input to 128 names. [M50](../pathstatus/README.md) checks individual
paths. Their restrictions apply, including the need for an explicit loose
empty tree. Exclude file-directory replacements, unborn HEAD, renames,
conflicts, mode changes, filters and untracked file discovery.

The [renderer](../../repostatus/src/lib.rt) checks every typed row, including
clean entries, for strict order, status and path validity. With 4,098 bytes
of scratch space and at least 1,049,088 output bytes, it proves acceptance,
the exact number of bytes used and the contents of that prefix. The
[first attempt](prefix.log) left the scratch buffer prefix unproved.
The [proof](../../repostatus/proofs/Lib.antt) uses the length of the split
to isolate the written bytes. The [optimized build](build.log) passed. A
[mutation](negative.log) that discarded changed rows failed verification.

Trust includes the specifications and Rattle toolchain, CLI framing, Python
orchestration, filesystem reads, zlib and hashing. The [driver](../../repostatus/status.py)
resolves HEAD and visits each merged path using separate processes. It
rereads the repository, assumes no concurrent edits and buffers the whole
report before writing. The proof begins with typed status rows. End-to-end
tests check the connections between the separately verified operations.

## Results

The [checked run](checked.log) matched all 14 executable copies to their
verdicts and 169 input hashes to the checkout. All 160 dependency files
matched the published parent. The [differential test](../../repostatus/test.py)
matched Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` on four snapshots.
An empty commit and a clean repository emitted nothing. Attached and
detached HEAD produced identical mixed changes, including a raw nested name.
Git used a separate byte-identical index. The original index stayed unchanged.

A missing object on the last path produced no partial report. The renderer
rejected six invalid lists and emitted exactly 1,049,088 bytes for 256
synthetic maximum-length rows. [Upstream t7508](upstream.log) passed 121
tests on Git with ten skips. See the [24-second demo](demo.mp4).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexfile indexsnapshot frames unframe loosepath looseread indexencode indexsequence indexpaths oidcodec indexlookup trees commits commitlink listtree directref headref stagediff workdiff pathstatus trackedpaths treefiles listfiles repostatus |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/repostatus/check.sh negative
docker exec "$box" bash /rt/rattle/repostatus/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexfile|indexsnapshot|frames|unframe|loosepath|looseread|indexencode|indexsequence|indexpaths|oidcodec|indexlookup|trees|commits|commitlink|listtree|directref|headref|stagediff|workdiff|pathstatus|trackedpaths|treefiles|listfiles|repostatus)/' evidence/repostatus/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t7508-status.sh` in the test directory.
The [check script](../../repostatus/check.sh) assembles sibling
packages, copies the tested binaries and runs the temporary repository test.
Use only disposable repositories. This writes objects and stages files.
