# M189 · Add a new source file to a Git index

[Watch the walkthrough](demo.mp4) or inspect the [comparison with pinned Git](checked.log).

The [test](../../statinsert/test.py) checks out the 14 decoder files from a public experiments snapshot in a disposable repository. Git creates a version 2 index with 2,349 entries, populated stat fields and a TREE cache. The test copies [M188’s Rattle source](../../statadd/src/lib.rt) into the working directory and runs the candidate first. Git reads back the staged bytes before running its own add on a separate index copy.

```bash
git --literal-pathspecs add -- blob/statadd/src/lib.rt
```

## Proof and trust

The [specification](../../statinsert/specs/Lib.antt) and [checked implementation](../../statinsert/src/lib.rt) require an empty prior record for the inserted path. The new entry carries exactly the supplied 40-byte stat prefix and canonical suffix with ID, flags, name and padding. Other records retain their names, IDs and complete original bytes. The [negative control](negative.log) omits the absence check and fails verification.

The [adapter](../../statinsert/cli.py) checks absence against the decoded index. It uses M161 for insertion batches, M156 for ordering, M183 to audit the result and M188 for already tracked paths. It trusts the host for complete coverage, row pairing, Linux stat observations and packing, filesystem operations, SHA-1, compression and the toolchain. The proof excludes races and crash recovery. An interrupted write can leave an unreferenced blob.

Scope covers a single regular non-executable file up to 99,999 bytes in a stable private SHA-1 repository without ignore rules, filters or conversions. The index must contain regular stage-zero entries in version 2 and fit within 1 MiB. The adapter drops the length-checked TREE cache and refuses other extensions, ambiguous timestamps on reused records and file-directory conflicts.

## Observations

The candidate staged 1,082 bytes of Rattle source. The insertion, repeated add and subsequent byte edit matched Git across 2,350 complete records, 191,927 bytes of staged listings, cached diffs and tree IDs. Every original record stayed byte-identical. The last edit changed the tree ID without inserting a duplicate.

All fourteen executables matched their verdicts. Eight invalid record choices failed. The adapter refused a held lock, missing file, symlink and unknown extension without replacing the index. The [upstream Git tests](upstream.log) passed 69 cases and skipped six for permission and filesystem prerequisites.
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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd statinsert |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/statinsert/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/statinsert/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t3700-*sh t3703-*sh t3704-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
