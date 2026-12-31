# M188 · Stage a tracked edit with observed file metadata

[Watch the walkthrough](demo.mp4) or inspect the [comparison with pinned Git](checked.log).

The [test](../../statadd/test.py) checks out the decoder package in a disposable repository with 2,349 staged files. Git creates the version 2 index and populates 14 stat records and a TREE cache. The test edits the decoder, runs the candidate first and reads the staged bytes through Git before running Git add on a separate index copy.

```bash
git --literal-pathspecs add -- blob/trees/src/lib.rt
```

## Proof and trust

The [specification](../../statadd/specs/Lib.antt) and [checked implementation](../../statadd/src/lib.rt) check complete records for the same path. The selected output must have exactly the supplied 40-byte stat prefix and the canonical suffix containing the ID, flags, name and padding. Every unrelated record retains its prior ID and bytes. The [negative control](negative.log) omits the prefix comparison and fails verification.

The [adapter](../../statadd/cli.py) reads the bytes and stat fields from one open descriptor. It uses M160 for the frame and ID replacement, M143 to write the blob and M183 to check the proposed index. It trusts the host for filesystem observations, packing Linux stat fields into ten big-endian words, path pairing, batch coverage, SHA-1, compression and installation. The toolchain is trusted. The proof excludes races, locks and crash recovery. An interrupted write can leave an unreferenced blob.

Scope covers one existing non-executable regular file up to 99,999 bytes, a stable private SHA-1 repository, no filters or conversions, and regular stage-zero version 2 indexes up to 1 MiB. The adapter drops the optional length-checked TREE cache. It rejects other extensions and ambiguous timestamps on unrelated records.

## Observations

The edited decoder, repeated add and return to the original source all matched Git on 2,349 complete index records, 191,853 bytes of staged listings, cached diffs and tree IDs. The first two runs staged exactly one modification. The final run recovered the original tree. All 2,348 unrelated records and all working files were unchanged by each add.

All twelve executables matched their verdicts. Eight invalid record choices failed. The adapter refused a held lock, an untracked file, a symlink and an unknown extension without replacing the index. The [upstream Git tests](upstream.log) passed 69 cases and skipped six for permission and filesystem prerequisites.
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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/statadd/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/statadd/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t3700-*sh t3703-*sh t3704-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
