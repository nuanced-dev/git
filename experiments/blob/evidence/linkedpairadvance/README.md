# M255 · Advance the linked branch to the paired child

[Walkthrough](demo.mp4) · [Test](../../linkedpairadvance/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

Git prepares two public experiments snapshots and the initial indexes in a disposable repository. M240 creates verified-git at the parent of main and M225 attaches review. M251 stages site/build.mjs and blob/recursivetree/main.rs from main. The [adapter](../../linkedpairadvance/cli.py) runs with Git off PATH. It writes the M253 tree once, creates the M254 child and advances the attached branch. An independent Git comparison uses copies of the index and object store taken before the write and a separate bare repository for update-ref.

## Proof boundary

The [contract](../../linkedpairadvance/specs/Lib.antt) and [kernel](../../linkedpairadvance/src/lib.rt) require the canonical tree line to carry the supplied root digest. M210 checks the linked revision, parent, branch and stored child against the proposed update. Success returns the proposed ref line. Removing the digest comparison failed the intended [return proof](negative.log).

The host supplies object hashes, traversal coverage, compression, filesystem operations, locking and orchestration. The test assumes stable private siblings, no concurrent writers, no reflogs, loose SHA-1 refs and objects, regular 100644 files and a stage-zero v2 index. It uses one parent, fixed identity and timestamp and a UTF-8 message. Objects can remain after a failed update. The walkthrough uses log excerpts.

## Results

Against Git dec13ab65fd1479d0d70a320aeac692fd289dcf2, 381 upstream tests passed and ten skipped.

All 32 executables matched their verdicts. The run recorded 582 SHA-256 hashes. Git independently reproduced the 2,337-path tree `4908bb376885d20faf10e5dd8780b55a0fedd9ab`, all 233 commit bytes and child ID `f9e4ae764ce0aa2244166c6fbb8fc7fb5db6bd6a`. The separate update-ref result matched the attached branch and linked HEAD. Strict fsck passed. The diff contained one addition and one modification. Both drafts, both indexes and main remained unchanged.

The adapter refused a stale parent, held lock and wrong branch. The executable refused a wrong root, mismatched linked revision and altered stored child.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock worktreeunlock newbranch linkednew lockedadd pastbranch linkedexisting linkedref linkedreftree linkedrefshow linkedrefrestore linkedrefcached linkedrefread linkedrefinsert linkedrefremove linkedrefpair linkedrefundo linkedwrite linkedstatus linkedpairtree linkedcommit linkedpaircommit bigadvance linkedadvance linkedpairadvance |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedpairadvance/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedpairadvance/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t1400-*sh t1100-*sh t3700-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
