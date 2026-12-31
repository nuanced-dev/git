# M192 · Stage additions, edits and deletions in one directory

[Watch the walkthrough](demo.mp4) or inspect the [comparison with pinned Git](checked.log).

The [test](../../statall/test.py) starts from a public experiments snapshot in a disposable repository. Git creates a version 2 index with 2,349 entries, 15 populated stat records and a TREE cache. The test edits the tree decoder and writer, removes `play.py`, creates `untracked.rt` and edits a tracked file outside the directory. Git reads back the staged package before running its own add on a separate index copy.

```bash
git --literal-pathspecs add -A -- blob/trees
```

## Proof and trust

The [specification](../../statall/specs/Lib.antt) and [implementation](../../statall/src/lib.rt) allow a missing prior record inside the requested directory. An existing prior record must match the path. Each descendant output carries the observed 40-byte stat prefix and canonical suffix including the staged ID. Outside the directory the ID and complete prior record must be unchanged. The [negative control](negative.log) omits the outside byte comparison.

The [adapter](../../statall/cli.py) uses M178 for tracked updates and deletions, M176 for insertions and M183 for an independent audit of the resulting index. The host supplies directory enumeration, complete batches, path pairing, missing-file observations and Linux stat packing. The toolchain, SHA-1, compression, filesystem and locking are trusted. The proof excludes races and crash recovery. An interrupted update can leave unreferenced blobs.

Scope covers an existing literal directory in a stable private SHA-1 repository without applicable ignore rules, filters or conversions. The union of tracked and observed files must contain 1–128 paths. The scan admits up to 512 descendant entries and refuses symlinks, nested repositories, local ignore files and attributes files. Regular non-executable files up to 99,999 bytes and stage-zero version 2 indexes up to 1 MiB are supported. The adapter discards a length-checked TREE cache and refuses other extensions and ambiguous timestamps on reused outside records.

## Observations

All three comparisons matched pinned Git on 2,349 complete index records, 191,858 bytes of staged listings, cached diffs and tree IDs. Git read back all 14 staged package files before its own add. The first run staged two edits, one addition and one deletion. The trailing slash produced the same tree. Restoring the edited files and running add again left only the addition and deletion staged. All 2,335 records outside the directory stayed byte-identical.

All 13 executables matched their verdicts. The checker rejected the negative control and the candidate refused six invalid record choices. A symlink, nested repository, held lock, partial directory name and unsupported extension each left the index unchanged. The [upstream Git tests](upstream.log) passed 95 cases and skipped six for permission and filesystem prerequisites.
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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd statinsert statall |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/statall/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/statall/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2200-*sh t2201-*sh t3700-*sh t3703-*sh t3704-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
