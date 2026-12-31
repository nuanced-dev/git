# M156 · Create a full experiments index

Run from the root of a private repository with no existing index, using the checked binaries and adapters from the replay.

```bash
python3 /path/to/bigindex/cli.py read-tree HEAD
```

The [test](../../bigindex/test.py) builds a disposable history from the same public experiments trees as [M155](../recursivediff/README.md). Git unpacks the inputs and prepares the commits. The candidate runs without Git on PATH. The [24-second recap](demo.mp4) presents the [recorded run](checked.log) at edited timing.

## What is checked

The [kernel](../../bigindex/src/lib.rt) proves the [batch contract](../../bigindex/specs/Lib.antt) for a 4,160-byte scratch buffer and at least 532,480 output bytes. For each accepted batch of up to 128 entries, paths are ordered, the first follows the supplied previous path, no two paths conflict as file and directory, and output contains exactly the specified version 2 records. Removing the boundary comparison [failed verification](negative.log).

The [adapter](../../bigindex/cli.py) uses the checked header encoder for the total count. It trusts M154 traversal, packet handling, batch boundaries and coverage, a global file-directory check, concatenation, SHA-1, zlib, stable filesystem observations, toolchain and specifications. It takes an exclusive lock and creates the absent index by hard link. The branch recheck cannot make the operation atomic with a ref update. [Role regressions](../../fixedroles/test.py) remain separate.

The profile covers attached first-parent loose SHA-1 trees, ordinary files and fresh indexes up to 1 MiB. This operation records blob IDs without validating blob contents. It refuses an existing index even when Git could replace it. The previous reader still has a 128-entry limit. Reading and updating these larger indexes with Git Verified remain open.

## Comparison

For each revision Git reads the candidate index with `ls-files -sz` and `write-tree`. The staged listing must match a separate Git `read-tree` and the resulting tree must equal the source. The raw file comparison uses Git `update-index --index-info` fed by `ls-tree -rz` to avoid the optional cache-tree extension.

Empty input [left the reference index absent](empty-oracle.log). The first test adjustment also [ran the setup too early](repeated-setup.log). The corrected test checks absence only after empty input and uses Git to add and remove one temporary entry to generate an empty index without extensions. Only tests were rerun after the [combined build](build.log).

| Source | Entries | Index bytes | Batches |
| --- | ---: | ---: | ---: |
| HEAD | 2,349 | 228,264 | 19 |
| HEAD~1 | 2,336 | 226,976 | 19 |
| HEAD~2 | 0 | 32 | 0 |

All three staged listings, tree IDs and synthetic indexes matched Git. The candidate refused a competing lock, a symlink, a missing late subtree, repeated and reversed batch boundaries and a file-directory conflict across distant batches. It preserved HEAD, the working directory and any existing index.

All five tested executables matched their verdicts. All 139 source hashes matched the workspace. The [upstream Git tests](upstream.log) passed 13 cases.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/bigindex/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/bigindex/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t1009-*sh t1012-*sh t1003-*sh t1008-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
