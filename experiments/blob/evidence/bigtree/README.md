# M163 · Write the full experiments tree

Run `python3 /path/to/bigtree/cli.py write-tree --missing-ok` from a private repository root with the checked tools. This operation writes tree objects and prints the root ID. It deliberately allows absent blobs and leaves the index unchanged.

The [test](../../bigtree/test.py) creates an [M156 index](../bigindex/README.md) for the 2,349-path public experiments snapshot and adds the M160 implementation with [M161](../biginsert/README.md). For each snapshot, Git Verified and pinned Git receive identical index bytes in separate repositories with empty object stores. Git Verified runs first without Git on PATH. The test checks the root IDs, recursive NUL-delimited listings and every decompressed loose tree frame, including its SHA-1. The [24-second recap](demo.mp4) presents the [recorded run](checked.log) at edited timing.

## Proof and trust

The old 128-entry directory limit excluded both `blob` and `blob/evidence`, with 168 and 183 entries respectively. The [kernel](../../bigtree/src/lib.rt) now checks the [directory contract](../../bigtree/specs/Lib.antt) through 256 entries with 9,999 output bytes available. It verifies component lengths, forbidden bytes, ID widths, strict Git key order and body capacity. On acceptance the output prefix and returned length match the specified serialization. Restoring the 128-entry limit [failed verification](negative.log).

The [adapter](../../bigtree/cli.py) groups M157 stage-zero paths, rejects file-directory conflicts and orders children using the directory slash rule. The [tree writer](../../treewrite/specs/Lib.antt) checks the serialized body before loose installation. We trust the host for complete grouping, recursion, child ID propagation, packet handling, SHA-1, compression and filesystem operations. We also trust the toolchain, specifications and stable private repository. Rechecking the listing cannot make the operation atomic with an index update. A late failure can leave unreferenced tree objects.

The supported input is an ordinary-file SHA-1 index in the [M157 profile](../bigstage/README.md) with component lengths through 255 bytes. Default write-tree with blob availability checks remains open. [Earlier role regressions](../../fixedroles/test.py) remain separate.

## Results

Every tree frame and recursive listing matched Git dec13ab65fd1479d0d70a320aeac692fd289dcf2. Neither candidate run changed its input index.

| Snapshot | Paths | Tree objects | Root ID |
| --- | ---: | ---: | --- |
| Original | 2,349 | 714 | `d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983` |
| Added M160 source | 2,350 | 716 | `d03f27217530b3b5cc6cc5c51ce13a7cf3ed8b0d` |

The empty tree and a directory of 256 files also matched Git. The candidate refused a 257-entry directory, damaged checksum and file-directory conflict. All 13 tested executables matched their verdicts. The 226 source hash checks covered 225 distinct files. All 41 [upstream Git tests](upstream.log) passed.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/bigtree/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/bigtree/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t0090-*sh t0093-*sh t1010-*sh t1012-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
