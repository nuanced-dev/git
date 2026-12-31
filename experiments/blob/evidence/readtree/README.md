# M70 · Populate a fresh index from a loose tree

Support `read-tree FULL_TREE_ID` only when the private repository has no index. Validate the exact ordered correspondence between supplied regular-file rows (lowercase hex ID and raw path) and the proposed M33 packet (20 raw ID bytes and the same path). Require a valid, strictly sorted, conflict-free M32 snapshot and literal paths. Support an empty root. Reject nested empty trees because the index cannot preserve them.

Before installation check every referenced blob. Use M34 with expected absence. Keep worktree bytes, existing indexes and foreign locks intact. Compare Git stage listings and reconstructed tree IDs on disposable repositories. Challenge substitutions, truncation and late corruption.

## Scope and trust

The [total checker](../../readtree/src/lib.rt) proves both directions of the [row predicate](../../readtree/specs/Lib.antt) with 4,160 and 532,480 bytes of scratch space. M32 validates the proposed index entries. M21 converts each proposed ID back to canonical text for comparison with the supplied listing. Each path must match byte for byte. The two lists must end together.

The [driver](../../readtree/import_tree.py) walks M22 listings with M51 path joins, verifies loose blob targets through M11, and passes the checked packet to M33 and M34. The proof assumes the supplied listing. Traversal, packet transport, hashing, decompression, lock handling and filesystem operations remain trusted along with the Rattle rules and toolchain. A filesystem failure after rename can report failure after publication.

Use a stable private SHA-1 repository. Require a full lowercase tree ID and supported loose objects with bodies up to 9,999 bytes. Limit traversal to 128 tree visits, 128 regular 100644 files, 16 components and 4,094 path bytes. No overwrites, merges, gitlinks, sparse checkouts or worktree updates. Git supports broader inputs including existing indexes. Compare the staged contents and reconstructed tree identity. Stat and extension bytes can differ.

The [optimized build](build.log) disables fallback. Ignoring path substitution [failed the proof](negative.log). The check restores the source before testing. Pinned Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` independently passed [36 upstream tests](upstream.log) across t1009, t1012 and t1014.

The [first comparison attempt](setup-failure.log) initialized the test repository relative to the temporary executable directory and then looked for it under a separate fixture root. The corrected harness enters the fixture root before initialization. The kernel and proof were unchanged.

## Results

The [corrected comparison](../../readtree/test.py) matched Git’s stage listings and reconstructed tree IDs for four imports, including empty and nested trees. Existing indexes, a foreign lock, a symlink and worktree edits survived. Missing and corrupt final blobs left no index. Ten invalid projections failed, including reordered rows, a substituted ID and a nonadjacent file/directory conflict.

The [checked run](checked.log) matched all six executable copies to their verdicts. All 112 package input hashes matched, including 103 files checked against the public parent. The [reviewed 24-second demo](demo.mp4) covers reconstruction, row checks, the proof mutation and refusal behavior.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall frames unframe loosepath looseread trees oidcodec listtree treefiles addfile readtree |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/readtree/check.sh negative
docker exec "$box" bash /rt/rattle/readtree/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|frames|unframe|loosepath|looseread|trees|oidcodec|listtree|treefiles|addfile|readtree)/' evidence/readtree/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh` in the test directory.
The [check script](../../readtree/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This creates private test repositories and installs temporary indexes.
