# M181 · Restore a staged directory

[Watch the walkthrough](demo.mp4) or inspect the [comparison with pinned Git](checked.log).

The [test](../../dirrestore/test.py) stages two edits, a deletion and an addition under the decoder package in a disposable copy of the public experiments tree. It also stages an edit in another package. The following command should leave only that outside edit staged.

```bash
git --literal-pathspecs restore --staged -- blob/trees
```

## Proof and trust

The [specification](../../dirrestore/specs/Lib.antt) and [checked implementation](../../dirrestore/src/lib.rt) require the same ordered paths and object IDs under the directory in both the supplied HEAD batch and the result. Each removal and insertion must be inside that directory. The request list must contain exactly the retained descendants. M180 checks the changes against the original index rows. The [negative control](negative.log) skips the HEAD comparison and fails verification.

The [adapter](../../dirrestore/cli.py) enumerates HEAD and the index, partitions their sorted union into batches of up to 128 paths and supplies the observations. The proof trusts complete enumeration, correct batching, toolchain and host I/O. M156 checks global ordering on encoding. The host rechecks HEAD, index and lock before one replacement. Parsing the command, SHA-1, compression, filesystem observations, locking, races and crash recovery remain outside the proof.

Scope covers one literal nonempty tracked directory, regular non-executable files, attached HEAD, loose SHA-1 objects and a stable private repository with an extensionless, zero-stat version 2 index up to 1 MiB. General pathspecs, conflicts and ordinary Git index metadata remain outside this operation.

The [first build](first.log) lacked a termination measure, also reported in the [initial control](initial-control.log). The [measure](../../dirrestore/proofs/Invariants.antt) counts remaining input rows. Each recursive call consumes one row. The repeated control uses that same measure.

## Observations

Restoring `blob/trees` unstaged two edits, one addition and one deletion. Only `blob/addfile/src/lib.rt` remained staged. The resulting tree matched Git at `8bdcef914645462dfd5f8465de34932a8564d385`. A repeat with a trailing slash left the index unchanged. Restoring `blob/addfile` then recovered the original 2,349-entry index byte for byte. The working edits, new file and deletion survived. All five staged listings, cached name-status diffs and tree IDs matched Git.

The candidate refused a held lock, a traversal path and an unmatched sibling without changing the index. It rejected five invalid batches including an omitted HEAD row and changes outside the directory. All 12 executables matched their verdicts. The separate [upstream Git tests](upstream.log) passed 57 cases.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/dirrestore/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/dirrestore/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2070-*sh t2072-*sh t1506-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
