# M240 · Create a branch at an earlier commit

[Walkthrough](demo.mp4) · [Test](../../pastbranch/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../pastbranch/cli.py) runs `branch verified-git HEAD~1` in a disposable primary repository. A linked worktree then attaches to that branch without populating files. The test builds a three-commit history from an empty tree and two public experiments snapshots. Pinned Git performs the corresponding operations in an independent copy. The candidate runs with Git off PATH.

## Proof boundary

The [contract](../../pastbranch/specs/Lib.antt) and [kernel](../../pastbranch/src/lib.rt) use M227 to validate the attached primary HEAD, source line and distinct destination name. M211 checks the supplied chain starting at that line. The proposed bytes must equal the selected ancestor line. The [initial run](first.log) stopped on a stale proof import. After correcting it, removing the proposed-line comparison failed only the intended [return proof](negative.log).

The host parses the depth (0–31), loads loose objects, inflates them, supplies SHA-1 digests and chooses paths. It rechecks the source and the lock contents and identity before installing by hard link. This assumes a stable private repository with simple lowercase branch names, loose SHA-1 refs, supported single-parent commits, no concurrent writes, reflogs, replacement objects or shallow history. Filesystem operations and durability remain outside the proof. Only temporary path prefixes are normalized for the worktree listing.

## Results

All five executables matched their verdicts. The comparison log records 120 SHA-256 hashes. Each 41-byte branch ref matched Git at depths zero, one and two. The attached worktree resolved to the parent and its tree matched the earlier experiments root. The primary HEAD, branch and index stayed unchanged.

The candidate refused excessive depth, inconsistent frames, wrong revisions, unsafe names and held locks. Repeating creation at another depth preserved the existing ref. All 244 upstream cases passed against Git dec13ab65fd1479d0d70a320aeac692fd289dcf2. The walkthrough presents excerpts from the test and proof logs.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock worktreeunlock newbranch linkednew lockedadd pastbranch |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/pastbranch/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/pastbranch/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t3200-branch.sh t1508-at-combinations.sh t2407-worktree-heads.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
