# M190 · Stage new files and edits in one Git index update

[Watch the walkthrough](demo.mp4) or inspect the [comparison with pinned Git](checked.log).

The [test](../../statmixed/test.py) edits the decoder and copies M188’s source and specification into a disposable repository. Git creates a version 2 index with 2,349 entries, 14 populated stat records and a TREE cache. The candidate stages all three files under one index lock. Git reads their staged bytes before running its own add on a separate index copy.

```bash
git --literal-pathspecs add -- blob/trees/src/lib.rt blob/statadd/src/lib.rt blob/statadd/specs/Lib.antt
```

## Proof and trust

The [specification](../../statmixed/specs/Lib.antt) and [implementation](../../statmixed/src/lib.rt) require a valid target record. Each nonempty request must equal the parsed target name. An empty request requires the original record with matching path and ID, byte for byte. A selected record carries the observed 40-byte stat prefix and the canonical suffix. If a prior record exists it must be complete and have the same path. The [negative control](negative.log) removes the request name comparison.

The [first attempt](first.log) left a proof obligation open. The parser only guarantees a name on success. Making validity explicit [left a combined return goal open](second.log). [Separating returns](split.log), [factoring the path check](bound.log) and [giving each branch its own contract](cases.log) still left obligations open when composing the two imported rules. The current implementation states the rule directly over parsed entries and byte slices. The [Rust driver](../../statmixed/main.rs) handles packet decoding outside the proof.

The [adapter](../../statmixed/cli.py) uses M176 to check the ID updates and insertions and M183 to audit the final index. The host supplies complete batches, request assignments, file observations and Linux stat packing. The toolchain, SHA-1, compression, filesystem and lock operations are trusted. The proof excludes races and crash recovery. A failure after blob installation can leave unreferenced objects.

Scope covers 1–128 distinct literal paths to regular non-executable files up to 99,999 bytes each in a stable private SHA-1 repository without ignore rules, filters or conversions. The stage-zero version 2 index must fit within 1 MiB. The adapter discards a length-checked TREE cache and refuses other extensions, ambiguous timestamps on reused records and file-directory conflicts.

## Observations

All three comparisons matched pinned Git on 2,351 complete records, 192,005 bytes of staged listings, cached diffs and tree IDs. Git read back all three staged files before its own add. Reversing the request order yielded the same tree. Staging the original decoder again left only the two additions. All 2,348 unrelated records stayed byte-identical.

The direct proof passed and the checker rejected the misdirected-request control. All 12 executables matched their verdicts. Six invalid record choices failed. A held lock, missing final path, duplicate request and unsupported extension each left the index unchanged. The [upstream Git tests](upstream.log) passed 69 cases and skipped six for permission and filesystem prerequisites.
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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd statinsert statmixed |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/statmixed/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/statmixed/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t3700-*sh t3703-*sh t3704-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
