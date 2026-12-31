# M249 · Stage an absent file from another branch

[Walkthrough](demo.mp4) · [Test](../../linkedrefinsert/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedrefinsert/cli.py) runs `--literal-pathspecs restore --staged --source=refs/heads/main -- blob/recursivetree/main.rs` with Git off PATH. M240 creates verified-git at the parent of main and M225 attaches review. Git prepares the public experiments snapshots and initial v2 indexes. The path is absent from the review index and contains a local draft on disk. Pinned Git independently stages the file on a copy of the initial index.

## Proof boundary

The [contract](../../linkedrefinsert/specs/Lib.antt) and [kernel](../../linkedrefinsert/src/lib.rt) bind the M245 branch argument and resolved tree request to one literal path. Each occurrence of that path in the new batch must carry the supplied decoded object ID. Removing those entries must recover the old batch in order. The [first mutation run](first.log) also surfaced a missing termination measure. After adding the remaining output length, removing the argument check alone failed the [return proof](negative.log).

The host checks absence and directory conflicts, inserts one entry, passes the M243 root and path lookup result between kernels and controls batch coverage. It also handles filesystem access, SHA-1, decompression and index installation under a lock. The metadata checker requires surviving records to remain byte-identical. The profile assumes stable private sibling directories, simple loose branches, regular 100644 files and an ordinary stage-zero v2 index without concurrent writers. The comparison covers entry records and excludes optional extensions. The walkthrough presents log excerpts.

## Results

All 22 executables matched their verdicts. The log records 446 SHA-256 hashes. All 69 upstream tests passed against Git dec13ab65fd1479d0d70a320aeac692fd289dcf2.

The staged Rust source contained 1,527 bytes from main. All 2,337 index records and the full staged listing matched Git. M247 matched both complete staged diffs. Against verified-git the sole addition occupied 29 output bytes. Against main two modifications and twelve deletions occupied 466 bytes.

The adapter refused a repeated insertion, a held lock, a missing branch and unsupported names. The kernel rejected inconsistent branch arguments, root lines, paths, requests and IDs. The working draft, refs, sibling metadata and primary index stayed unchanged.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock worktreeunlock newbranch linkednew lockedadd pastbranch linkedexisting linkedref linkedreftree linkedrefshow linkedrefrestore linkedrefcached linkedrefread linkedrefinsert |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedrefinsert/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedrefinsert/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t2070-*sh t2072-*sh t1506-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
