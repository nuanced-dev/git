# M256 · Recover both committed files in a detached worktree

[Walkthrough](demo.mp4) · [Test](../../linkedpaircheckout/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

Git prepares two public experiments snapshots and initial indexes in a disposable repository. M251 stages site/build.mjs and blob/recursivetree/main.rs over independent drafts. M255 advances the linked verified-git branch. M224 registers a fresh sibling detached at the child and M248 reads the advanced branch into its private index. M218 selects the two literal names and M217 writes the files. Candidate commands run with Git off PATH.

## Proof boundary

The [contract](../../linkedpaircheckout/specs/Lib.antt) and [kernel](../../linkedpaircheckout/src/lib.rt) require distinct paths. For each path M222 checks identical source and sibling stage records for the supplied path and ID, identical staged, committed and copied bytes, and a different working draft. Removing the distinctness check failed the [return proof](negative.log).

The host supplies the observations and connects the steps. Git reads committed bodies for comparison and independently checks the tree, child and branch update. Hashing, traversal coverage, compression, filesystem access, locking and orchestration remain trusted. This run assumes stable private siblings, no concurrent writers or reflogs, loose SHA-1 refs and objects, regular 100644 files and stage-zero v2 indexes. The check accepts fields up to 99,999 bytes. The test uses fixed identity and time and one parent. The walkthrough presents log excerpts.

## Results

The detached sibling at `f9e4ae764ce0aa2244166c6fbb8fc7fb5db6bd6a` matched all 2,337 stage rows. Its two selected files matched the staged bytes and Git’s committed bodies exactly, with 21,318 bytes of site code and 1,527 bytes of Rust. Both original drafts and all three indexes survived checkout unchanged. Strict fsck passed. The executable rejected duplicate paths, altered rows, changed copies and draft substitution.

All 38 executables matched their verdicts. The run recorded 646 SHA-256 hashes. Against pinned Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`, 391 upstream tests passed and 12 skipped.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock worktreeunlock newbranch linkednew lockedadd pastbranch linkedexisting linkedref linkedreftree linkedrefshow linkedrefrestore linkedrefcached linkedrefread linkedrefinsert linkedrefremove linkedrefpair linkedrefundo linkedwrite linkedstatus linkedpairtree linkedcommit linkedpaircommit bigadvance linkedadvance linkedpairadvance linkedrecheckout linkedfiles linkedpopulate linkedpaircheckout |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedpaircheckout/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedpaircheckout/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t1400-*sh t1100-*sh t3700-*sh t2005-*sh t2006-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
