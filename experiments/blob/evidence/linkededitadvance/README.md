# M262 · Advance the linked branch while keeping two later drafts

[Walkthrough](demo.mp4) · [Test](../../linkededitadvance/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

Git prepares disposable linked worktrees from two public experiments snapshots and disables reflogs before creating refs. M258 stages edits to `site/build.mjs` and `blob/recursivetree/main.rs`. The harness edits both files again. The [adapter](../../linkededitadvance/cli.py) calls M260 once to write the staged tree, uses M261 to construct the child and conditionally advances the attached branch. Candidate commands run with Git off PATH.

Git independently writes the tree and child using copies of the index and object store taken before the candidate writes. A separate bare repository supplies the update-ref comparison. M257 checks both paths against Git status before and after. The walkthrough presents log excerpts.

## Proof boundary

The [contract](../../linkededitadvance/specs/Lib.antt) and [kernel](../../linkededitadvance/src/lib.rt) require the original symbolic HEAD to equal the second observation before the update. M255 checks the root against the tree line, the resolved revision against the current branch and expected parent, and the stored commit against the intended body. Success returns the exact proposed ref line. Removing the first HEAD comparison failed the intended [return proof](negative.log).

The host associates observations with paths, computes hashes, compresses and installs objects, and manages locks and filesystem writes. Equal snapshots cannot rule out intervening writes. This test assumes stable private siblings, no concurrent writers, loose SHA-1 refs and objects, no reflogs or filters, a stage-zero v2 index and two regular non-executable files with later drafts. The wrapper uses a fixed identity and timestamp, a UTF-8 message and a commit body of at most 9,999 bytes. A failed ref update can leave unreferenced objects.

## Results

The linked branch advanced from `9f9b02ea22ce1267ae8fa3bc24392dd60de1ec46` to `d388c2dab11edfedbb797740c88e3fb46120ca86`. Git reproduced the 2,349-path tree `052f11adc048814cb8fc84f1a6b0e38b7aadb22a`, all 236 child bytes, the child ID and the branch line. Strict fsck passed. Only the site and Rust files changed. Both moved from `MM` to ` M` in porcelain status. Their later drafts, main and all three indexes were preserved.

All 29 executables matched their verdicts. The log records 552 hashes, including 455 prior public inputs checked against the preceding snapshot. The harness rejected stale parents, a wrong branch, detached HEAD and a held lock. Direct probes rejected a changed HEAD, wrong root, mismatched revision and altered stored child. Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed 502 upstream cases and skipped 20. These cases exercise reference Git separately from the candidate comparison.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath linkedshow bigstatus linkedstatus linkedpairstatus linkedpairadd statfile linkedattach linkedwrite linkedpairtree linkededittree linkedcommit linkedpaircommit linkededitcommit bigadvance linkedadvance linkedpairadvance linkededitadvance |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkededitadvance/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkededitadvance/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t1400-*sh t1100-*sh t3700-*sh t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
