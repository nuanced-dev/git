# M250 · Unstage a file absent from the source branch

[Walkthrough](demo.mp4) · [Test](../../linkedrefremove/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedrefremove/cli.py) runs `--literal-pathspecs restore --staged --source=refs/heads/verified-git -- blob/recursivetree/main.rs` with Git off PATH. Git prepares the public experiments snapshots and initial indexes. M240 creates verified-git at the parent of main and M225 attaches review. M249 stages the file from main over an independent working draft. Pinned Git independently unstages it on a copy of the index.

## Proof boundary

The [contract](../../linkedrefremove/specs/Lib.antt) and [kernel](../../linkedrefremove/src/lib.rt) check the M245 branch argument and resolved tree request for one literal path. Each supplied source batch must exclude that path. Each staged batch must satisfy the counted removal relation for that path and decoded ID, preserving all other entries in order. An [initial type error](first.log) in the empty case was fixed before the [negative control](negative.log) rejected omission of the source absence check alone.

The host resolves the root via M243, traverses all source trees, passes batches to the checker and requires one removal overall. Traversal coverage, filesystem access, hashing, decompression and installation under the lock remain trusted. The profile assumes stable private sibling directories, simple loose branches, regular 100644 files, a stage-zero v2 index and no concurrent writers. The comparison covers entry records and excludes optional extensions. The walkthrough presents log excerpts.

## Results

All 23 executables matched their verdicts. The log records 461 SHA-256 hashes. All 69 upstream tests passed against Git dec13ab65fd1479d0d70a320aeac692fd289dcf2.

Removing the staged addition returned the index from 2,337 to 2,336 entries. All records matched Git. The 190,768-byte listing matched both Git and the pre-insertion listing. M247 matched the empty staged diff against verified-git and the 495-byte diff against main. The draft stayed on disk. Refs, linked metadata and the primary index remained unchanged.

The adapter refused a held lock, missing branch, present source path, corrupt subtree and repeated removal. Direct tests rejected inconsistent names, root, request, ID and removal count, plus a source batch containing the selected path.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock worktreeunlock newbranch linkednew lockedadd pastbranch linkedexisting linkedref linkedreftree linkedrefshow linkedrefrestore linkedrefcached linkedrefread linkedrefinsert linkedrefremove |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedrefremove/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedrefremove/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t2070-*sh t2072-*sh t1506-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
