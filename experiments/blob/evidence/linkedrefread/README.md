# M248 · Populate a linked index from another branch

[Walkthrough](demo.mp4) · [Test](../../linkedrefread/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedrefread/cli.py) runs `read-tree refs/heads/main` with Git off PATH. Git prepares two public experiments snapshots and the primary index. M240 creates verified-git at the parent and M225 attaches review without an index. The test writes an independent site/build.mjs draft. Pinned Git uses an alternate index for its own read-tree and copies for write-tree.

## Proof boundary

The [contract](../../linkedrefread/specs/Lib.antt) and [kernel](../../linkedrefread/src/lib.rt) require a qualified branch matching the supplied simple name, a canonical tree line matching the traversal ID and M216 exact index records for the supplied entries in each batch. Omitting the branch argument check failed the intended [return proof](negative.log).

M243 resolves the shared loose ref. The host supplies its result, traverses trees, hashes and decompresses objects, sequences batches, checks the index envelope and reads back the staged listing before installation. It rechecks the root and lock identity and links the lock file into place only if the index is absent. This orchestration and the filesystem remain trusted. The profile assumes stable private sibling directories, no concurrent writers, loose SHA-1 objects and refs, regular 100644 entries and a missing v2 index destination. Existing indexes are outside this operation. The walkthrough presents log excerpts.

## Results

All 22 executables matched their verdicts. The log records 448 SHA-256 hashes. All 25 upstream cases passed against Git dec13ab65fd1479d0d70a320aeac692fd289dcf2.

Git and the candidate produced the same 191,853-byte staged listing for 2,349 entries and the same root tree. M247 matched Git on both branches. The staged diff against main was empty. Against verified-git it contained 13 additions and two modifications in 495 bytes. The working draft, linked HEAD, refs and primary index stayed unchanged.

A held lock, missing branch and unsupported names left the index absent. The candidate refused to replace an existing index. The kernel rejected mismatched branch names, a malformed root line, a different traversal ID, a changed source ID and a damaged record tail.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock worktreeunlock newbranch linkednew lockedadd pastbranch linkedexisting linkedref linkedreftree linkedrefshow linkedrefrestore linkedrefcached linkedrefread |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedrefread/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedrefread/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t1009-*sh t1012-*sh t1003-*sh t1008-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
