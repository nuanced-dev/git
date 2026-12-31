# M252 · Unstage a replacement and addition under one index lock

[Walkthrough](demo.mp4) · [Test](../../linkedrefundo/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedrefundo/cli.py) runs `--literal-pathspecs restore --staged --source=refs/heads/verified-git -- site/build.mjs blob/recursivetree/main.rs` with Git off PATH. Git prepares the public experiments snapshots and initial indexes. M240 creates verified-git at the parent of main and M225 attaches review. M251 stages both files from main over two local drafts. Pinned Git independently unstages them on a copy of the resulting index.

## Proof boundary

The [contract](../../linkedrefundo/specs/Lib.antt) and [kernel](../../linkedrefundo/src/lib.rt) compose M246 replacement and M250 counted removal. Both operations share one branch and root line. Each replacement output serves as the removal input. Every supplied source batch must exclude the removed path. Omitting the removal check failed the intended [return proof](negative.log).

The host resolves the root via M243, traverses the source tree, supplies the IDs and batches, and requires one removal overall. It checks the metadata for each step before installing the final index under a single lock. Traversal coverage, filesystem access, hashing, decompression and orchestration remain trusted. The profile assumes stable private siblings, simple loose branches, regular 100644 files, a stage-zero v2 index and no concurrent writers. Comparisons exclude optional extensions. The walkthrough presents log excerpts.

## Results

All 23 executables matched their verdicts. The log records 473 SHA-256 hashes. All 69 upstream tests passed against Git dec13ab65fd1479d0d70a320aeac692fd289dcf2.

The staged index returned from 2,337 to 2,336 entries. All records matched Git. The 190,768-byte listing matched the original listing before M251. M247 matched Git on the empty staged diff against verified-git and the 495-byte diff against main. Both drafts, refs, linked metadata and the primary index stayed unchanged.

The adapter refused a held lock, missing branch, present second source path, corrupt subtree and repeated removal. Direct checks rejected inconsistent requests, a stale intermediate batch, a lost entry, a present path and the wrong removal count.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock worktreeunlock newbranch linkednew lockedadd pastbranch linkedexisting linkedref linkedreftree linkedrefshow linkedrefrestore linkedrefcached linkedrefread linkedrefinsert linkedrefremove linkedrefpair linkedrefundo |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedrefundo/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedrefundo/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t2070-*sh t2072-*sh t1506-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
