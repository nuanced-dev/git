# M258 · Stage two tracked edits under one linked index lock

[Walkthrough](demo.mp4) · [Test](../../linkedpairadd/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedpairadd/cli.py) handles two distinct literal tracked files in a linked worktree.

```sh
git --literal-pathspecs add -- site/build.mjs blob/recursivetree/main.rs
```

Git prepares disposable worktrees from two public experiments snapshots. The candidate runs with Git off PATH. It takes one private index lock, reads both edits and builds the intermediate and final indexes in memory. It checks the working files again before replacing the index once. The harness reads each staged blob before Git stages the same paths in an alternate index. It compares stage listings, the index header and all raw entry bytes, excluding extensions and checksum. M257 checks the two status records. The walkthrough shows log excerpts with escaped NUL delimiters.

## Proof boundary

The [contract](../../linkedpairadd/specs/Lib.antt) and [kernel](../../linkedpairadd/src/lib.rt) require strictly ordered paths and two valid replacements through one shared intermediate batch. Each batch has at most 128 rows. Row paths and unrelated IDs must survive both transitions. Removing the second check failed the intended [return proof](negative.log). Existing kernels check linked destinations, blob frames, stat records and encoded entries.

The host checks that both paths occur, covers all batches, supplies file observations and hashes, compresses objects and handles locking and replacement. The proof does not cover crashes or concurrent writers. An error can leave unreferenced blobs. This profile assumes stable private siblings, a stage-zero SHA-1 v2 index, loose objects, regular non-executable files of at most 99,999 bytes and no filters. A missing input is refused here. Staging a deletion is outside this operation.

## Results

Both runs matched all 2,349 Git entry records. The two edited files totaled 22,877 staged bytes. After the harness restored their original contents and passed the paths in reverse order, the two staged files totaled 22,845 bytes and status was clean. The primary and sibling indexes stayed unchanged.

A held lock, a missing second file and a duplicate path each left the review index unchanged. The executable also rejected a broken intermediate batch and incorrect final records. All 17 executables matched their verdicts. The run recorded 404 SHA-256 hashes. Against Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`, 202 upstream tests passed and 16 skipped.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath linkedshow bigstatus linkedstatus linkedpairstatus linkedpairadd |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedpairadd/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedpairadd/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t3700-*sh t3703-*sh t3704-*sh t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
