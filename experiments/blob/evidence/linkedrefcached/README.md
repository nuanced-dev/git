# M247 · Compare a linked index with either shared branch

[Walkthrough](demo.mp4) · [Test](../../linkedrefcached/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedrefcached/cli.py) runs `diff --cached --name-status -z --no-renames refs/heads/main` with Git off PATH. The review worktree is attached to verified-git one commit behind main. The test compares both branches before and after M246 stages site/build.mjs from main. The working file contains an independent draft.

## Proof boundary

The [contract](../../linkedrefcached/specs/Lib.antt) and [kernel](../../linkedrefcached/src/lib.rt) require the exact qualified branch name, a canonical tree line matching the traversal ID and M215 alignment between supplied tree entries, staged records and change rows. They specify the exact output length and bytes for each accepted batch. Omitting the qualified name comparison failed the intended [return proof](negative.log).

M243 resolves the shared loose ref. The host passes its result into the traversal and checker, controls file access, hashing, decompression, batch coverage and concatenation, and rereads the tree line and staged listing. These steps remain trusted. The profile assumes stable private sibling directories, simple branch names, loose SHA-1 objects, regular 100644 files and a stage-zero v2 index. Git prepares the two public experiments snapshots and initial indexes. M240 creates the branch and M225 attaches the worktree. The walkthrough presents log excerpts.

## Results

All 22 executables matched their verdicts. The log records 440 SHA-256 hashes. All 118 upstream cases passed against Git dec13ab65fd1479d0d70a320aeac692fd289dcf2.

The complete NUL-delimited results matched Git. Against main the diff shrank from 495 to 478 bytes as one of two modifications disappeared and 13 deletions remained. Against verified-git it grew from zero to 17 bytes for the one staged modification. A missing branch returned 128 with empty stdout. Each comparison preserved the linked index, primary index, refs and working draft. The checker rejected mismatched branch names, malformed tree lines, a different traversal ID, altered paths and duplicate records.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock worktreeunlock newbranch linkednew lockedadd pastbranch linkedexisting linkedref linkedreftree linkedrefshow linkedrefrestore linkedrefcached |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedrefcached/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedrefcached/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t4000-*sh t4002-*sh t4044-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
