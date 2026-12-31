# M179 · Unstage deletions and edits together

[Watch the 24-second walkthrough](demo.mp4) or inspect the [comparison with pinned Git](checked.log).

In a disposable copy of the public experiments tree, M178 stages edits to the decoder and writer and removes the script from the index. Restore selected paths from HEAD with the following commands.

```bash
git --literal-pathspecs restore --staged -- blob/trees/play.py blob/trees/main.rs
git --literal-pathspecs restore --staged -- blob/trees/src/lib.rt
```

## Proof and limits

The [specification](../../restoredeleted/specs/Lib.antt) and [checked implementation](../../restoredeleted/src/lib.rt) compose two batch checks. M175 requires existing selected paths to take their supplied HEAD IDs while retaining the other rows. M176 requires inserting exactly the supplied missing rows into that intermediate result. A [negative control](negative.log) drops the insertion check and fails verification.

The [adapter](../../restoredeleted/cli.py) trusts the host to enumerate the index and HEAD, select and partition the requested rows, supply authentic IDs and cover the batches in order. It checks the index, lock and HEAD again before replacing the index. The proof trusts the toolchain and excludes command parsing, SHA-1, compression, filesystem observations, locking, races and crash recovery.

This covers 1–128 distinct literal regular file paths present in attached HEAD, loose SHA-1 objects and a stable private repository with a canonical zero-stat, extensionless version 2 index up to 1 MiB. Staged additions absent from HEAD still require the separate M177 operation.

## Observations

All 11 executables matched their verdicts. The retry reused the same checked binaries and rejected five altered batches.

The [test](../../restoredeleted/test.py) compared each operation with pinned Git on an alternate index. The first restore returned `play.py` to the index while leaving it deleted on disk. Only `src/lib.rt` remained staged. The second restore recovered all 2,349 original entries byte for byte. Both staged listings, cached name-status diffs and tree IDs matched Git. The working edits and untracked file survived. A held lock, repeated path and path absent from HEAD left the index unchanged. All 57 separate [upstream Git tests](upstream.log) passed.

The [first run](first.log) failed after the Git comparisons. The test expected the insertion relation to reject merging a new row `a` after an existing row `b`. That relation preserves the order within each input stream and permits both interleavings. The regression now checks the accepted interleaving explicitly and requires the [M156 encoder](../../bigindex/src/lib.rt) to reject the reversed paths before installation. A separate substitution checks the inserted object ID.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/restoredeleted/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/restoredeleted/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2070-*sh t2072-*sh t1506-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
