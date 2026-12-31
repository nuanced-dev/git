# M178 · Stage tracked edits and deletions in a directory

[Watch the 24-second demo](demo.mp4) or inspect the [Git comparison](checked.log).

In a disposable copy of the public experiments tree, `git --literal-pathspecs add -u -- blob/trees` selected 14 tracked files from 2,349 entries. The candidate staged edits to `main.rs` and `src/lib.rt` and the deletion of `play.py` in one index replacement. The new `untracked.rt` and an edit in `blob/addfile` stayed out. Repeating with a trailing slash left the result unchanged.

The [test](../../trackedupdate/test.py) matched pinned Git on all 2,348 remaining entries (191,784 listing bytes), the 66-byte cached name-status diff and tree `7113e6e1dcb8948d1dfad15cbe4ebd6c74606d06`. The candidate refused a held lock, symlink, directory conflict, unmatched prefix and six invalid batches. Ten executables matched their verdicts. The separate [upstream Git tests](upstream.log) passed 78 cases and skipped six.

## Proof and trust

The [specification](../../trackedupdate/specs/Lib.antt), [implementation](../../trackedupdate/src/lib.rt) and [proof](../../trackedupdate/proofs/Invariants.antt) require each dropped path to be a descendant and the request list to cover exactly the surviving descendants in each supplied batch. M177 checks the removals and replacements against supplied IDs while preserving other entries. The [negative control](negative.log) removes the directory check on dropped paths and fails verification.

The [host](../../trackedupdate/cli.py) supplies complete ordered batches, working file bytes, absence observations and object IDs. It rechecks the index, lock and working observations before replacement. We trust the toolchain, adapters, SHA-1, zlib and filesystem in a stable private repository. Races and crash recovery remain outside the proof. Failed installation can leave loose objects.

This covers one literal directory with 1–128 tracked descendants, regular non-executable files through 99,999 bytes, loose objects and an extensionless synthetic version 2 index through 1 MiB with zero stat fields. Filters, mode changes, submodules and general Git indexes remain outside scope.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/trackedupdate/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/trackedupdate/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2200-*sh t2201-*sh t3700-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
