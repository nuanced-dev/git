# M191 · Update a tracked directory in a populated Git index

[Watch the walkthrough](demo.mp4) or inspect the [comparison with pinned Git](checked.log).

The [test](../../statupdate/test.py) starts from a public experiments snapshot in a disposable repository. Git creates a version 2 index with 2,349 entries, 15 populated stat records and a TREE cache. The test edits the tree decoder and writer, removes `play.py`, creates an untracked file and edits a tracked file outside the directory. The candidate runs first. Git reads the remaining staged files before running its own add on a separate index copy.

```bash
git --literal-pathspecs add -u -- blob/trees
```

## Proof and trust

The [specification](../../statupdate/specs/Lib.antt) and [implementation](../../statupdate/src/lib.rt) require each surviving row to have a prior record with the same path. The M170 component matcher selects descendants. Inside the directory, each output record carries the supplied 40-byte stat prefix and canonical suffix including the staged ID. Outside, the ID and complete original bytes must be unchanged. The [negative control](negative.log) omits the outside byte comparison.

The [adapter](../../statupdate/cli.py) uses M178 to check tracked coverage, deletions and changes per batch. M188 supplies file reads and M183 checks the encoded result. The host supplies complete batches, path pairing, missing-file observations, Linux stat packing and packet decoding. The toolchain, SHA-1, compression, filesystem and locking are trusted. The proof excludes races and crash recovery. An interrupted update may leave unreferenced blobs.

Scope covers one literal directory with 1–128 tracked regular non-executable files up to 99,999 bytes each, in a stable private SHA-1 repository without filters or conversions. The stage-zero version 2 index must fit within 1 MiB. The adapter drops a length-checked TREE cache and refuses other extensions and ambiguous cached timestamps on reused outside entries.

## Observations

All three comparisons matched pinned Git on 2,348 complete index records, 191,784 bytes of staged listings, cached diffs and tree IDs. Git read back all 13 remaining package files before its own add. The trailing slash produced the same tree. The untracked file and the edit outside the package stayed unstaged. After restoring both edited files and running add again, only the deletion remained staged. All 2,335 outside records stayed byte-identical.

All 12 executables matched their verdicts. The checker rejected the negative control. Six invalid record choices failed. A held lock, partial directory name and unsupported extension each left the index unchanged. The [upstream Git tests](upstream.log) passed 78 cases and skipped six for permission and filesystem prerequisites.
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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd statinsert statupdate |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/statupdate/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/statupdate/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2200-*sh t2201-*sh t3700-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
