# M157 · List every staged experiments path

Run `python3 /path/to/bigstage/cli.py ls-files -sz` at the root of a private repository with the checked executable beside the adapter. The [24-second recap](demo.mp4) presents the [recorded comparisons](checked.log) at edited timing.

The [test](../../bigstage/test.py) uses the two public experiments trees from [M156](../bigindex/README.md) and an empty tree. Git prepares disposable history. For each snapshot Git Verified and Git independently create an index. The reader runs with Git absent from PATH. Its output on both indexes matches pinned Git byte for byte, and the index contents stay unchanged.

| Revision | Rows | Output bytes | Batches |
| --- | ---: | ---: | ---: |
| HEAD | 2,349 | 191,853 | 19 |
| HEAD~1 | 2,336 | 190,768 | 19 |
| HEAD~2 | 0 | 0 | 0 |

## Proof and trust

For at most 128 records and at least 530,560 bytes of output space, the [kernel](../../bigstage/src/lib.rt) accepts exactly the [ordered prefixes](../../bigstage/specs/Lib.antt) following the supplied previous path. Success yields exact stage-zero rows including raw path bytes and NUL terminators, the last path and the untouched suffix. Ignoring the previous path [failed verification](negative.log). All six tested executables matched their verdicts and 146 source hashes matched the workspace.

The [Rust driver](../../bigstage/main.rs) calls the checked header decoder and carries the count, path and suffix between batches. We trust that loop, output buffering, the [Python adapter](../../bigstage/cli.py), SHA-1, stable filesystem observations, toolchain and specifications. The driver accepts no extension or one length-delimited TREE extension whose payload it ignores. The profile covers private SHA-1 version 2 indexes up to 1 MiB with ordinary 100644 entries under the [entry rules](../../indexentry/specs/Lib.antt). Listing does not validate blob contents or update the large index. The [role regressions](../../fixedroles/test.py) remain separate.

The comparison covered 127, 128, 129, 256 and 257 rows including tab, newline and non-UTF-8 bytes. Eight malformed or unsupported inputs produced no partial output, including repeated and reversed paths at the final batch boundary with recomputed checksums. All 15 [upstream tests](upstream.log) passed on Git dec13ab65fd1479d0d70a320aeac692fd289dcf2.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/bigstage/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/bigstage/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t3002-*sh t3004-*sh t3006-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
