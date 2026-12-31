# M210 · Advance a linked branch in a disposable repository

[Watch the walkthrough](demo.mp4) · [Build and comparisons](checked.log) · [Test](../../linkedadvance/test.py)

The [adapter](../../linkedadvance/cli.py) takes a simple branch name, expected parent and `-m MESSAGE`. M202 resolves the linked HEAD and M208 writes the staged tree. M209 prepares a single child, which the adapter installs and reads back. The [kernel](../../linkedadvance/src/lib.rt) checks that the independently resolved revision equals the current shared branch line and that the supplied symbolic HEAD names that branch. The [contract](../../linkedadvance/specs/Lib.antt) also requires M166’s parent, tree and exact stored body checks before returning the proposed ref line. The [negative control](negative.log) omits the independent revision check and leaves the theorem open.

The host supplies a stable private sibling layout, expected paths, filesystem observations, SHA-1, zlib, process wiring, directory grouping, batch coverage, locking and atomic replacement. A loose ref update rechecks the expected old ID under lock. The host assumes no concurrent changes to HEAD, index or objects. A failed update can leave unreachable objects. This profile uses a fixed identity and timestamp, one unsigned child, loose SHA-1 objects, loose refs, no reflogs, no hooks and a bounded stage-zero index. The test uses disposable history made from public experiments subtrees, a separate Git object store and a separate bare repository for Git’s ref update.

## Observed results

The disposable review branch advanced from `9f9b02ea22ce1267ae8fa3bc24392dd60de1ec46` to `74110dcf52c5491e4d0a67ff8f1c8fe452c2bddd`. Git independently produced the same 219 commit bytes and branch value. The 2,349-path tree contained the 11,284-byte staged decoder. The 11,295-byte working copy remained intact. Strict fsck passed. Main, the detached checkout’s HEAD and all three indexes stayed unchanged.

The adapter refused a stale parent, a different branch, detached HEAD and an existing lock. The kernel refused a mismatched revision and altered child bytes. All 21 executables matched their verdicts. The [upstream tests](upstream.log) recorded 381 passes and 10 skips.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedwrite linkedcommit bigadvance linkedadvance |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedadvance/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedadvance/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t1400-*sh t1100-*sh t3700-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
