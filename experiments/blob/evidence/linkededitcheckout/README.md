# M263 · Check out both staged edits and compare the two worktrees

[Walkthrough](demo.mp4) · [Test](../../linkededitcheckout/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

Git prepares disposable worktrees from two public experiments snapshots with reflogs disabled. M258 stages edits to `site/build.mjs` and `blob/recursivetree/main.rs`. Both files receive further edits before M262 advances the attached branch. Independent Git comparisons use a copied index and object store and a separate bare repository for update-ref.

M224 registers a fresh detached sibling at the child. M248 reads the shared branch into its missing index. M218 selects the two literal paths and M217 checks them out. M257 compares status with Git for **those two paths only**. Other indexed files are intentionally absent. Candidate commands run with Git off PATH. The walkthrough presents log excerpts.

## Proof boundary

The [contract](../../linkededitcheckout/specs/Lib.antt) and [kernel](../../linkededitcheckout/src/lib.rt) require a canonical shared branch line identifying the expected child and equal to the detached HEAD line. M256 checks that the two paths are distinct, the original and replica stage rows match each path and object ID, and each supplied staged body equals the committed and copied bytes while differing from its later draft. After correcting an argument-count error in the call to M256, ignoring detached HEAD failed the intended [return proof](negative.log).

The host connects these observations to the repository, traverses trees, hashes and decompresses objects, manages locks and writes files. The proof checks supplied values and assumes the host supplies the corresponding observations. The run uses stable private siblings, loose SHA-1 objects and refs, a stage-zero v2 index, two regular non-executable files under 100,000 bytes, fixed commit metadata, no concurrent writers, filters or reflogs.

The comparison log records 675 hashes. Four additional [M256 input hashes](pair-inputs.log) were collected separately from the same build workspace. All 565 prior public input hashes matched the preceding public snapshot.

## Results

The detached worktree at `d388c2dab11edfedbb797740c88e3fb46120ca86` matched all 2,349 stage rows and recovered 22,877 bytes across the two selected files. Both paths were clean there. Git and M257 reported ` M` for each in the original worktree. Both drafts and four indexes survived checkout unchanged. Git independently reproduced the tree, all 236 commit bytes and the branch update. Strict fsck passed.

All 35 executables matched their verdicts. The checker refused mismatched child IDs, branch lines and detached HEADs, duplicate paths, altered rows and copies, and a draft substituted with the copied content. Separately, Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed 512 upstream cases and skipped 22.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock worktreeunlock newbranch linkednew lockedadd pastbranch linkedexisting linkedref linkedreftree linkedrefshow linkedrefrestore linkedrefcached linkedrefread linkedrefinsert linkedrefremove linkedrefpair linkedrefundo linkedwrite linkedstatus linkedpairtree linkedcommit linkedpaircommit bigadvance linkedadvance linkedpairadvance linkedrecheckout linkedfiles linkedpopulate linkedpaircheckout bigstatus linkedpairstatus linkedpairadd linkededittree linkededitcommit linkededitadvance linkededitcheckout |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec -w /rt/rattle "$BOX" bash -c 'sha256sum linkedpaircheckout/{BUILD.bazel,src/lib.rt,proofs/*.antt,specs/*.antt}'
docker exec "$BOX" bash /rt/rattle/linkededitcheckout/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkededitcheckout/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t1400-*sh t1100-*sh t3700-*sh t2005-*sh t2006-*sh t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
