# M241 · Check out an earlier commit on a new linked branch

[Walkthrough](demo.mp4) · [Test](../../pastworktree/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../pastworktree/cli.py) runs `worktree add -b verified-git review HEAD~1` with Git off PATH. The test starts from a disposable three-commit history containing two public experiments snapshots. Pinned Git runs the corresponding operation in an independent copy. The test normalizes the temporary directory prefixes in the binary worktree listings. Git checks for differences using a copy of the candidate index.

## Proof boundary

The [contract](../../pastworktree/specs/Lib.antt) and [kernel](../../pastworktree/src/lib.rt) combine M240 ancestor selection and M202 attached HEAD resolution for the same destination and proposed ref bytes. Ignoring the sibling HEAD failed the [return proof](negative.log). The adapter checks the proposed metadata before creating the branch and checks the installed HEAD and ref again after M233 populates the sibling.

The host parses depth (0–31), supplies paths, object data and SHA-1 digests, inflates loose objects, checks occupancy and performs filesystem writes. The profile assumes a stable private layout, simple names, an attached primary, supported single-parent history, loose SHA-1 refs and objects, regular files and no concurrent writers, hooks, filters or reflogs. A late failure can leave a branch or partial checkout. The walkthrough presents excerpts from the test and proof logs.

## Results

All 19 executables matched their verdicts. The comparison log records 447 SHA-256 hashes. The candidate selected parent `d87a3f9d5f165f80d7d828e4fe8e5a7102905765`. The attached HEAD, root tree, worktree listing and 2,336 staged entries matched Git. All 2,336 working files matched in content and permission bits, totaling 36,657,934 bytes. Git reported a clean diff.

The candidate refused inconsistent HEADs, unsafe names, held locks and occupied destinations. Repeating the operation preserved the primary HEAD, main branch and both indexes.

Across six upstream scripts on Git dec13ab65fd1479d0d70a320aeac692fd289dcf2, 491 tests passed. Two collision cases skipped because the filesystem lacked case folding and Unicode normalization.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock worktreeunlock newbranch linkednew lockedadd pastbranch linkedexisting pastworktree |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/pastworktree/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/pastworktree/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t3200-branch.sh t1508-at-combinations.sh t2400-worktree-add.sh t2407-worktree-heads.sh t2005-checkout-index-symlinks.sh t2006-checkout-index-basic.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
