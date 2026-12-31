# M184 · Restore a Git index with cached file metadata

[Watch the walkthrough](demo.mp4) or inspect the [comparison with pinned Git](checked.log).

The [test](../../statrestore/test.py) asks Git to create a version 2 index with `read-tree`, populate ten stat records with `checkout-index -u` and cache the tree with `write-tree`. It then edits the site builder on disk. The candidate and Git run the following operations on separate index copies in a disposable repository.

```bash
git --literal-pathspecs restore --staged --source=HEAD~1 -- .
git --literal-pathspecs restore --staged --source=HEAD~0 -- .
```

## Proof and trust

The [specification](../../statrestore/specs/Lib.antt) and [checked implementation](../../statrestore/src/lib.rt) validate a fresh target record with zero stat fields. An existing record must have the same path. When its blob ID matches, the entire original record must survive. A changed ID or missing prior row requires exactly the fresh record. The [negative control](negative.log) skips the ID comparison and fails verification. Earlier [reserved keyword](parse.log) and [missing import](import.log) failures are retained.

The [adapter](../../statrestore/cli.py) selects the source with M182, matches paths and checks the final index with M183. It trusts complete traversal, batching, filesystem observations, the toolchain, SHA-1 and compression. The host refuses to reuse a record whose cached modification time is at least the old index timestamp. It assumes a stable private repository and accurate stat data. Locking, races and crash recovery remain outside the proof.

Scope covers attached first-parent history, loose SHA-1 objects and regular non-executable stage-zero files in version 2 indexes up to 1 MiB. The reader allows one length-checked TREE extension. The writer discards this optional cache without interpreting its contents. Other extensions, conflicts and packed storage remain outside scope.

The [first run](first.log) reached the parent record comparison and then stopped because a test-local variable shadowed the original record map. The retry uses distinct names and the same checked binaries.

## Observations

The parent restore matched Git on all 2,336 complete records. The unchanged site README retained its metadata while the changed builder’s stat fields were cleared. Restoring the current tip matched all 2,349 records. Both staged listings, cached diffs and tree IDs agreed with Git. The local edit and package files survived. The comparison covers individual records and excludes the optional TREE cache.

The candidate refused six invalid record choices, an unknown extension, a held lock and invalid ancestor requests. Ten executables matched their verdicts and the binary hashes were identical across runs. All 57 separate [upstream Git tests](upstream.log) passed.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/statrestore/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/statrestore/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2070-*sh t2072-*sh t1506-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
