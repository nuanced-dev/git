# M215 · Full linked index against a historical tree

[Walkthrough](demo.mp4) · [Build and comparisons](checked.log) · [Differential test](../../linkedcached/test.py) · [Upstream tests](upstream.log)

The [adapter](../../linkedcached/cli.py) implements `diff --cached --name-status -z --no-renames HEAD~N` over the entire linked index. M213 resolves the first-parent tree, M154 reads loose trees and M198 reads stage zero from the linked worktree. The host walks the sorted union in windows of 128 paths and buffers output until both inputs have been rechecked.

The [kernel](../../linkedcached/src/lib.rt) requires the supplied traversal ID to equal the ID in the canonical historical root line. The [contract](../../linkedcached/specs/Lib.antt) includes M157’s alignment of supplied paths, IDs, raw stage rows and proposed changes. Each accepted batch yields exactly the specified output prefix and length. The [negative control](negative.log) removes the ID comparison and leaves the return theorem open.

The host supplies stable private sibling paths, filesystem observations, object hashing, zlib, process wiring, tree traversal, association of the old rows with the root and complete batch coverage. The proof is per batch. The profile covers bounded loose SHA-1 objects, first-parent depths 0–31, attached or detached linked HEAD, v2 stage-zero indexes and regular 100644 files. Packed storage, merges, mode changes, rename detection and concurrent updates remain outside the profile.

## Observed results

All four comparisons matched pinned Git byte for byte. The 2,349-entry review index compared with its parent produced 495 bytes covering 13 additions and two modifications. Loading the 2,336-entry parent index in review and comparing with the tip produced 495 bytes covering 13 deletions and two modifications. Matching snapshots returned empty output on both attached and detached checkouts. Each comparison preserved all three indexes and primary HEAD.

All nine executables matched their verdicts. The build log records 360 SHA-256 hashes. All 118 upstream tests passed. The kernel refused a different traversal ID, a missing LF, an altered stage path and a duplicated row without emitting output.

## Replay

Use a disposable container prepared with [setup.sh](../../setup.sh) and [reference.sh](../../reference.sh). Run from the repository root with BOX set to the container name. The pack includes the two selected subtrees and their descendants only. On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
old=$(git rev-parse 85681139c748fa499b67e1d0273e31069a5d17de:experiments)
new=$(git rev-parse 2154dd44cabd8ca9b85c73841a7daae99fd03c9a:experiments)
test "$old" = a63b22ed16404665f01c5fb49c7b5c1249312f4c
test "$new" = d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983
pack=$(mktemp)
printf '%s\n' "$old" "$new" | git pack-objects --stdout --revs >"$pack"
cd experiments/blob
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$BOX" tar xf -
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread trees listtree oidcodec treepath largeblob loosewrite largewrite \
  showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite \
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedcached/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedcached/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t4000-*sh t4002-*sh t4044-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
