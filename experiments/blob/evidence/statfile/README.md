# M186 · Restore one staged file while preserving sibling records

[Watch the walkthrough](demo.mp4) or inspect the [comparison with pinned Git](checked.log).

The [test](../../statfile/test.py) asks Git to create a version 2 index with ten populated stat records and a TREE cache. It edits the site builder on disk, then runs these commands on separate index copies in a disposable repository.

```bash
git --literal-pathspecs restore --staged --source=HEAD~1 -- site/build.mjs
git --literal-pathspecs restore --staged --source=HEAD~1 -- blob/recursivetree/main.rs
git --literal-pathspecs restore --staged --source=HEAD~0 -- blob/recursivetree/main.rs
git --literal-pathspecs restore --staged --source=HEAD~0 -- site/build.mjs
```

## Proof and trust

The [specification](../../statfile/specs/Lib.antt) and [checked implementation](../../statfile/src/lib.rt) apply M184’s metadata rule to each proposed record. When the parsed target name differs from the literal request, the complete record must equal its prior bytes. The [negative control](negative.log) removes that requirement and fails verification.

The [adapter](../../statfile/cli.py) uses M182 for source selection, M180 for removing, replacing and inserting named rows and M183 for an independent check of the encoded index. It trusts complete traversal, batching, matching prior records by path, filesystem observations, the toolchain, SHA-1 and compression. It rejects ambiguous cached timestamps on reuse. Locking, races and crash recovery remain outside the proof.

Scope covers a stable private repository, one literal file, attached first-parent history, loose SHA-1 objects and regular non-executable stage-zero files in version 2 indexes up to 1 MiB. The writer discards the optional length-checked TREE cache. Other extensions, conflicts and packed storage remain outside scope.

## Observations

All four restores matched pinned Git on complete index records, staged listings, cached name-status diffs and tree IDs. The parent lacked `blob/recursivetree/main.rs`. Restoring it staged one deletion and preserved all 2,348 other records byte for byte, including seven siblings and the staged site change. Bringing the file back left only the site change staged. Restoring the current site builder returned all 2,349 entries to the tip tree with an empty staged diff. The working edit and all eight package files survived.

All 11 executables matched their verdicts. The checker rejected six invalid metadata choices and six changes outside the requested file. The adapter refused a held lock, unknown extension, directory request, trailing slash and invalid sources. The separate [upstream Git tests](upstream.log) passed 57 cases.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statfile |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/statfile/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/statfile/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2070-*sh t2072-*sh t1506-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
