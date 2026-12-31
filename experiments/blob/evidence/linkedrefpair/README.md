# M251 · Stage a replacement and addition under one index lock

[Walkthrough](demo.mp4) · [Test](../../linkedrefpair/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedrefpair/cli.py) runs `--literal-pathspecs restore --staged --source=refs/heads/main -- site/build.mjs blob/recursivetree/main.rs` with Git off PATH. M240 creates verified-git at the parent of main and M225 attaches review. Git prepares the public experiments snapshots and initial indexes. The test writes two independent drafts. Pinned Git runs the same restore on a copy of the original index.

## Proof boundary

The [contract](../../linkedrefpair/specs/Lib.antt) and [kernel](../../linkedrefpair/src/lib.rt) compose M246 replacement with M249 insertion. The two literal requests share one branch and root line. In every supplied batch, the replacement output is the insertion input. Removing the added path from the final batch recovers that intermediate batch. Skipping the insertion check failed the intended [return proof](negative.log).

The host checks that the first path exists and the second is absent, resolves both IDs, inserts one entry, controls batch coverage and verifies the metadata for each step. Only the final index is installed. Filesystem access, lock handling, hashing, decompression and orchestration remain trusted. The profile assumes stable private siblings, simple loose branches, regular 100644 files, a stage-zero v2 index and no concurrent writers. Comparisons exclude optional extensions. The walkthrough presents log excerpts.

## Results

All 22 executables matched their verdicts. The log records 454 SHA-256 hashes. All 69 upstream tests passed against Git dec13ab65fd1479d0d70a320aeac692fd289dcf2.

The staged site and Rust sources contained 21,318 and 1,527 bytes. All 2,337 records and the complete staged listing matched Git. The 46-byte diff against verified-git showed one addition and one modification. The 449-byte diff against main showed one modification and twelve deletions. Both drafts, refs, linked metadata and the primary index remained unchanged.

A missing second path left the original index byte-identical. The adapter refused a held lock, duplicate path and missing branch. The kernel rejected inconsistent requests, wrong IDs, a stale intermediate batch and a dropped record.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock worktreeunlock newbranch linkednew lockedadd pastbranch linkedexisting linkedref linkedreftree linkedrefshow linkedrefrestore linkedrefcached linkedrefread linkedrefinsert linkedrefremove linkedrefpair |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedrefpair/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedrefpair/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t2070-*sh t2072-*sh t1506-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
