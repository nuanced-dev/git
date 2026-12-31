# M71 · Reconstruct a fresh index from HEAD

Support `read-tree HEAD` in a stable private SHA-1 repository with no index. Require the resolved ID, canonical loose path and supplied digest to agree. Accept only a canonical supported commit frame. Return the decoded tree field exactly and pass it to M70. Reject unborn HEAD, damaged objects and existing indexes.

Compare Git stage listings and tree IDs on attached and detached commits, including a merge whose tree differs from both parents. Challenge a first-parent substitution in the proof and protect worktree edits and foreign locks.

## What the proof covers

[The selector](../../readhead/src/lib.rt) combines M11 frame verification with M15 tree selection. With the documented buffer capacities it succeeds exactly for the [specified inputs](../../readhead/specs/Lib.antt), returning the canonical tree ID. [Switching to the first parent](negative.log) breaks the theorem. See the [positive build](build.log).

The [first run](digest-assumption.log) incorrectly expected a message edit to fail with the original digest supplied. A changed message can remain valid. The checker compares the supplied digest with the requested ID. The [host](../../readhead/import_head.py) must compute that digest over the actual inflated bytes. The regression exercises both cases and substitutes an entire valid commit in the object store.

Trust includes the Rattle toolchain and specifications, Rust input framing, Python orchestration, hashlib, zlib and the filesystem. Assume stable private loose objects and refs, no replacements or concurrent HEAD changes, and the [M70 restrictions](../readtree/README.md) on recursive traversal and publication. This command creates a missing index only. It does not replace an existing index.

## Evidence

The [test](../../readhead/test.py) uses Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` and independent indexes in a disposable repository. The [upstream suites](upstream.log) passed 35 tests.

The [isolated rerun](checked.log) matched all nine tested executables to their verdicts. The 141 package input hashes include 132 checked against the published parent. All four stage listings and reconstructed tree IDs matched Git. Both implementations returned 128 for unborn HEAD. Existing indexes, later edits and a foreign lock survived. Missing or corrupt objects left no index. Nine packet challenges were rejected, including the changed message with a recomputed digest.

[Watch the 24-second review](demo.mp4).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall frames unframe loosepath looseread trees oidcodec listtree treefiles addfile readtree commits commitlink directref headref readhead |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/readhead/check.sh negative
docker exec "$box" bash /rt/rattle/readhead/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|frames|unframe|loosepath|looseread|trees|oidcodec|listtree|treefiles|addfile|readtree|commits|commitlink|directref|headref|readhead)/' evidence/readhead/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh` in the test directory.
The [check script](../../readhead/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This creates private test repositories and installs temporary indexes.
