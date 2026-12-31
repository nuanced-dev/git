# M260 · Write a tree from two staged edits and exclude later drafts

[Walkthrough](demo.mp4) · [Test](../../linkededittree/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

Git prepares disposable linked worktrees from two public experiments snapshots. M258 stages edits to site/build.mjs and blob/recursivetree/main.rs under one lock. The harness edits both files again. The [adapter](../../linkededittree/cli.py) reads the staged blobs, calls M253 write-tree once, resolves both paths under that root and checks the stored bytes. Candidate commands run with Git off PATH. The harness compares against Git using a separate index and object store copied before the write. M257 compares two-file status before and after. The walkthrough uses log excerpts.

## Proof boundary

The [contract](../../linkededittree/specs/Lib.antt) and [kernel](../../linkededittree/src/lib.rt) require two distinct staged paths, requests sharing a root and matching stage rows. For each path the stored body must equal the staged body and differ from the working draft. Omitting the second staged-body comparison failed the intended [return proof](negative.log).

This audit requires divergent drafts for the two named paths. Ordinary write-tree also accepts clean files. A failed audit can leave unreferenced objects. The host connects observations to IDs and paths, traverses the index, hashes and compresses bytes and handles filesystem operations. The test assumes stable private siblings, a stage-zero SHA-1 v2 index, loose objects, regular non-executable files and no filters or concurrent writers. Selected bodies are bounded at 99,999 bytes each.

## Results

Git independently reproduced tree `052f11adc048814cb8fc84f1a6b0e38b7aadb22a` and its 2,349-path recursive listing. The staged site file contained 21,334 bytes and the Rust file 1,543 bytes. Strict fsck passed and diff-tree reported exactly those two modifications. Both files showed `MM` before and after the write. Both drafts, all refs and three indexes stayed unchanged.

The executable refused altered requests, stage rows, IDs, bodies and draft substitution. All 24 executables matched their verdicts. The log records 469 SHA-256 hashes. Against Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`, 226 upstream tests passed and 16 skipped.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath linkedshow bigstatus linkedstatus linkedpairstatus linkedpairadd statfile linkedattach linkedwrite linkedpairtree linkededittree |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkededittree/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkededittree/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t0090-*sh t0093-*sh t1010-*sh t1012-*sh t3700-*sh t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
