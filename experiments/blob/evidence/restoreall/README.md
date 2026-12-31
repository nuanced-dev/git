# M180 · Unstage additions, edits and deletions together

[Watch the walkthrough](demo.mp4) or inspect the [comparison with pinned Git](checked.log).

The [test](../../restoreall/test.py) uses a disposable copy of the public experiments tree. M178 stages two edits and a deletion in the decoder package. M176 stages one new file. The first command should unstage three paths and leave only the decoder edit staged. The second should recover the initial index without touching working files.

```bash
git --literal-pathspecs restore --staged -- blob/trees/play.py blob/trees/untracked.rt blob/trees/main.rs
git --literal-pathspecs restore --staged -- blob/trees/src/lib.rt
```

## Proof and limits

The [specification](../../restoreall/specs/Lib.antt) and [checked implementation](../../restoreall/src/lib.rt) share one list of retained rows between two checks. Reinserting the supplied drops must recover the old batch exactly. M179 checks replacement of selected edits and insertion of missing paths using the supplied HEAD rows. The [negative control](negative.log) skips the first check and fails verification. Global ordering still depends on the separate M156 index encoder.

The [adapter](../../restoreall/cli.py) enumerates HEAD and the index, classifies requests, supplies IDs and partitions sorted paths into batches. These observations and complete coverage are trusted. The host rechecks HEAD, the index and the lock before replacing the index once. The proof trusts the toolchain and excludes command parsing, SHA-1, compression, filesystem observations, locking, races and crash recovery.

Scope covers 1–128 distinct literal regular file paths present in attached HEAD or the index, loose SHA-1 objects and a stable private repository with a canonical zero-stat, extensionless version 2 index up to 1 MiB. Directory requests, conflicts and ordinary Git index metadata remain outside this operation.

## Observations

The first restore left only `blob/trees/src/lib.rt` staged. The second recovered the original 2,349-entry index byte for byte. The working edits survived, the script stayed deleted on disk and the new file became untracked. All four staged listings, cached name-status diffs and tree IDs matched Git. The final tree was `d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983`.

A held lock, duplicate request and unknown path left the index unchanged. The checker refused five altered output batches and three incorrect removal lists. The ordering regression confirmed that M156 rejects reversed paths. All 12 executables matched their verdicts and 57 separate [upstream Git tests](upstream.log) passed.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/restoreall/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/restoreall/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2070-*sh t2072-*sh t1506-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
