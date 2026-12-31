# M246 · Restore a staged file from another branch

[Walkthrough](demo.mp4) · [Test](../../linkedrefrestore/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedrefrestore/cli.py) runs `--literal-pathspecs restore --staged --source=refs/heads/main -- site/build.mjs` with Git off PATH, then restores the same entry from refs/heads/verified-git. The disposable history contains two public experiments snapshots. M240 creates verified-git at the parent and M225 attaches review. Git prepares the initial v2 indexes. The test writes a local draft and compares each operation with pinned Git on a copy of the starting index.

## Proof boundary

The [contract](../../linkedrefrestore/specs/Lib.antt) and [kernel](../../linkedrefrestore/src/lib.rt) check the M245 branch argument and resolved tree request and M207 replacement for one literal path. Each supplied batch must preserve the paths and all unrelated IDs. The selected entry must receive the supplied decoded ID. Skipping the branch argument check failed the intended [return proof](negative.log).

The host constructs the branch argument, passes the M243 root into the checked component lookup and supplies the resulting ID. It selects files, computes hashes, inflates loose objects, sequences batches and installs the index with an exclusive lock after rereading the index and root. These steps remain trusted. The profile assumes stable private sibling directories, simple loose branches, regular tracked files present on both sides, no filters or concurrent writes and an ordinary SHA-1 v2 index. The comparison covers entry records, not optional index extensions. The walkthrough presents excerpts from the logs.

## Results

All twenty executables matched their verdicts. The comparison log records 421 SHA-256 hashes. Both restores matched all 2,336 index entry records and the complete staged listing from Git. The staged file contained 21,318 bytes from main and 21,207 bytes after returning to verified-git. The staged diff was then empty while the working draft remained modified.

A held lock, missing branch and unsupported sources left the index unchanged. The kernel refused inconsistent branch, root, request, path and replacement ID inputs. The primary index, refs and sibling metadata remained unchanged. All 69 upstream tests passed against Git dec13ab65fd1479d0d70a320aeac692fd289dcf2.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock worktreeunlock newbranch linkednew lockedadd pastbranch linkedexisting linkedref linkedreftree linkedrefshow linkedrefrestore |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedrefrestore/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedrefrestore/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t2070-*sh t2072-*sh t1506-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
