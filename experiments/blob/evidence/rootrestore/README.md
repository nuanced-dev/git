# M183 · Restore the whole index from an earlier commit

[Watch the walkthrough](demo.mp4) or inspect the [comparison with pinned Git](checked.log).

The [test](../../rootrestore/test.py) imports two adjacent public experiments trees into disposable first-parent history above an empty root. It starts with the newer index, eight checked-out package files and a local edit to the site builder. The pathspec is a literal dot at the repository root.

```bash
git --literal-pathspecs restore --staged --source=HEAD~1 -- .
git --literal-pathspecs restore --staged --source=HEAD~0 -- .
git --literal-pathspecs restore --staged --source=HEAD~2 -- .
git --literal-pathspecs restore --staged --source=HEAD~0 -- .
```

## Proof and trust

The [specification](../../rootrestore/specs/Lib.antt) and [implementation](../../rootrestore/src/lib.rt) require one valid index record per supplied source entry in order, with identical path and raw object ID and no trailing record bytes. Recursion consumes one [source row](../../rootrestore/proofs/Invariants.antt) per step. The [negative control](negative.log) removes the ID comparison and fails verification.

The [adapter](../../rootrestore/cli.py) uses M182 to select and traverse the tree, M156 to encode the index and M157 to independently decode the complete proposed listing. It checks the header and checksum, supplies record batches of up to 128 entries and rechecks HEAD, index and lock before one replacement. Complete enumeration, batch boundaries, CLI parsing, SHA-1, compression, toolchain and filesystem behavior remain trusted. The proof excludes races and crash recovery.

This operation assumes a stable private repository with attached HEAD, loose SHA-1 objects, regular non-executable files and a canonical zero-stat version 2 index up to 1 MiB without extensions. It accepts canonical decimal first-parent depths 0–31 within available history. Packed storage, ordinary index metadata and arbitrary revision expressions remain outside scope.

## Observations

All four staged listings, cached name-status diffs and resulting tree IDs matched pinned Git. The parent restored 2,336 entries with 13 staged deletions and two modifications. The empty ancestor staged all 2,349 deletions. Both returns to the current tip recovered the original index byte for byte. HEAD stayed fixed, the eight checked-out package files remained intact and the local site edit survived.

The candidate refused a held lock and invalid sources. Changing the final record’s object ID, path, mode or padding failed verification even after recomputing the checksum. All nine executables matched their verdicts. The separate [upstream Git tests](upstream.log) passed 57 cases.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/rootrestore/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/rootrestore/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2070-*sh t2072-*sh t1506-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
