# M244 · Compare shared branches from a linked worktree

[Walkthrough](demo.mp4) · [Test](../../linkedrefdiff/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedrefdiff/cli.py) runs `diff --name-status -z --no-renames refs/heads/verified-git refs/heads/main` with Git off PATH. The test uses a disposable repository containing two public experiments snapshots. M240 creates verified-git at the parent and M225 attaches review without checkout. Pinned Git moves and restores main and supplies the comparison of stdout bytes and exit status.

## Proof boundary

M243 resolves both shared branch trees. The [contract](../../linkedrefdiff/specs/Lib.antt) and [kernel](../../linkedrefdiff/src/lib.rt) require both canonical root lines to match their respective traversal IDs. M155 checks alignment against the two supplied file lists, ordering across the supplied boundary and exact NUL-delimited output. Removing the second ID comparison failed the intended [return proof](negative.log).

The host chooses paths, inflates loose objects, computes SHA-1, traverses directories through the checked tree reader, partitions the union into batches of up to 128 paths and rechecks both root lines before releasing output. Completeness of the traversal and batch sequence remains trusted. This profile assumes stable private sibling metadata, simple fully qualified local branches, loose SHA-1 objects and regular 100644 files. It excludes concurrent changes, renames and mode changes. The walkthrough presents excerpts from the logs.

## Results

All eight executables matched their verdicts. The log records 219 SHA-256 hashes. All six comparisons matched Git. Forward output contained 13 additions and two modifications in 495 bytes. Reverse output contained 13 deletions and two modifications in 495 bytes. Comparing a branch with itself or moving main to the parent produced empty output. Restoring main restored the forward diff. The missing branch returned exit 128 and empty stdout.

The candidate rejected mismatched traversal IDs, a missing LF, an altered path and a duplicate row. Primary HEAD, index and sibling metadata were preserved. All 118 upstream tests passed against Git dec13ab65fd1479d0d70a320aeac692fd289dcf2.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock worktreeunlock newbranch linkednew lockedadd pastbranch linkedexisting linkedref linkedreftree linkedrefdiff |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedrefdiff/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedrefdiff/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t4000-*sh t4002-*sh t4044-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
