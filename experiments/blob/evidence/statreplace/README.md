# M187 · Replace one staged object ID in a Git index

[Watch the walkthrough](demo.mp4) or inspect the [comparison with pinned Git](checked.log).

The [test](../../statreplace/test.py) checks out the 14 decoder package files in a disposable repository. Git creates a version 2 index with populated stat fields and a TREE cache. A local edit differs from both the staged source and a second blob prepared by Git. The two implementations run on separate index copies.

```bash
git update-index --cacheinfo 100644,$id,blob/trees/src/lib.rt
```

## Proof and trust

The [specification](../../statreplace/specs/Lib.antt) and [checked implementation](../../statreplace/src/lib.rt) require a matching prior path and a canonical target record with cleared stat fields. The selected output equals that target even when the ID stays the same. Every other output retains its prior bytes and ID. The [negative control](negative.log) substitutes the prior record on the selected path and fails verification.

The [adapter](../../statreplace/cli.py) uses M159 for the requested ID and M183 to check the final encoding. It trusts row pairing, complete batching, filesystem observations, SHA-1 and the toolchain. Object existence and type are unchecked. Locks, races and crash recovery remain outside the proof.

Scope covers one existing regular non-executable stage-zero path, a lowercase nonzero SHA-1 ID and a stable private Git version 2 index up to 1 MiB. The writer discards an optional length-checked TREE cache and refuses other extensions and ambiguous timestamps on reused rows.

## Observations

All three runs matched Git on 2,349 complete records, 191,853 bytes of staged listings, cached diffs and tree IDs. Submitting the existing ID cleared the decoder’s cached metadata and produced no staged diff. The alternate ID staged exactly one modification. Reading the staged decoder returned the edited blob. Restoring the original ID recovered the initial tree. All 2,348 other records and all 14 working files stayed byte-identical.

All ten executables matched their verdicts. The verifier rejected eight invalid record choices. The adapter refused an existing lock, unknown path, null ID and unsupported extension without changing the index. The [upstream Git tests](upstream.log) passed 25 cases.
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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statreplace |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/statreplace/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/statreplace/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2101-*sh t2102-*sh t2103-*sh t2107-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
