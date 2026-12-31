# M253 · Write a tree and check both staged files

[Walkthrough](demo.mp4) · [Test](../../linkedpairtree/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedpairtree/cli.py) runs `write-tree` with Git off PATH. Git prepares the two public experiments snapshots and initial indexes. M240 creates verified-git at the parent of main and M225 attaches review. M251 stages site/build.mjs and blob/recursivetree/main.rs from main while each working file contains a separate draft. The test copies the index and object store before the candidate writes trees. Pinned Git then runs write-tree on those copies.

## Proof boundary

The [contract](../../linkedpairtree/specs/Lib.antt) and [kernel](../../linkedpairtree/src/lib.rt) require distinct paths. Both tree requests must use the same canonical root line. Each supplied lookup ID and path must match its own regular stage-zero row. Omitting the second check failed the intended [return proof](negative.log).

M208 writes the tree. The host connects its output to both lookups and supplies the results and rows to the checker. Filesystem access, traversal coverage, hashing, decompression and orchestration remain trusted. This adapter expects the two named files, stable private siblings, regular 100644 entries, loose SHA-1 objects and a stage-zero v2 index without concurrent writers. A failed readback can leave unreferenced objects. The walkthrough presents log excerpts.

## Results

All 27 executables matched their verdicts. The log records 508 SHA-256 hashes. All 110 upstream tests passed against Git dec13ab65fd1479d0d70a320aeac692fd289dcf2.

Both writers produced tree `4908bb376885d20faf10e5dd8780b55a0fedd9ab` and identical recursive listings for all 2,337 paths. Before Git wrote its tree, the test recovered the 21,318-byte site source and 1,527-byte Rust source from the candidate tree. Each matched the staged version from main and differed from the working draft.

Strict fsck passed. The parent comparison showed exactly the site modification and Rust addition. Both indexes, refs, linked metadata and drafts stayed unchanged. The adapter refused a missing path. The checker rejected duplicate paths, mixed roots, incorrect IDs and damaged rows.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock worktreeunlock newbranch linkednew lockedadd pastbranch linkedexisting linkedref linkedreftree linkedrefshow linkedrefrestore linkedrefcached linkedrefread linkedrefinsert linkedrefremove linkedrefpair linkedrefundo linkedwrite linkedstatus linkedpairtree |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedpairtree/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedpairtree/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t0090-*sh t0093-*sh t1010-*sh t1012-*sh t2070-*sh t2072-*sh t1506-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
