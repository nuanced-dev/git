# M149 · Recover a reverted edit through HEAD~1

Use the checked binaries and adapters in a private, stable SHA-1 repository on an attached loose branch.

```bash
python3 /path/to/ancestorpath/cli.py rev-parse --verify HEAD~1:src/lib.rt
python3 /path/to/ancestorpath/cli.py cat-file blob HEAD~1:src/lib.rt
```

The [recap](demo.mp4) uses the [recorded run](checked.log). The [test](../../ancestorpath/test.py) uses 14 files from experiments/blob/trees at public commit `cf39e2b2df82a5c4e0d4a7eb9f9d22955f67681a` in a disposable three-commit history. After restoring the original source, the parent still contains the edited decoder.

| Request after restoration | Blob | Bytes |
| --- | --- | ---: |
| HEAD~0:src/lib.rt | 90bafc68a1fd60a125ec20ea961c8c5635708156 | 11,268 |
| HEAD~1:src/lib.rt | 8a46023c8f2f2d80f8932ba10d1533c7704ade89 | 11,283 |
| HEAD~2:src/lib.rt | 90bafc68a1fd60a125ec20ea961c8c5635708156 | 11,268 |

## Proof and trust

With adequate buffers the [kernel](../../ancestorpath/src/lib.rt) proves [acceptance in both directions](../../ancestorpath/specs/Lib.antt) and the exact selected root tree ID. The attached branch supplies the starting commit. The checked chain contains exactly one more commit than the requested distance, with every link following the first parent. The separately supplied commit for tree selection must have the selected ID. Omitting that comparison [failed verification](negative.log).

The [adapter](../../ancestorpath/cli.py) parses the revision, gathers loose frames, supplies SHA-1 digests, walks the selected tree with M141 and reads blobs with M142. Trust includes stable files, correct digest computation, zlib, argument and packet handling, subprocess orchestration, specifications, toolchain and verdict provenance. Checking the branch again cannot detect a change away and back. The [role regressions](../fixedroles/test.py) remain separate.

Use HEAD or HEAD~N with one or two decimal digits, distance 0–31, at most 16 literal path components, supported tree modes, 9,999-byte commit and tree body limits and 99,999-byte blobs. Git supplied unpacked inputs. This reads earlier contents without changing the index or worktree. Staging that earlier version and full-root traversal remain separate steps.

## Checks

The [combined build](build.log) covered 19 candidates. Their tested copies matched their verdicts, and 250 source hashes matched the checkout. The candidate ran without Git on PATH. Exit codes and stdout matched pinned Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` for 12 ancestor queries, six beyond-root refusals and the 21 existing HEAD comparisons. Wrong depth, a different commit with the same tree, and missing or altered intermediate commits were refused. Strict fsck passed after restoration. [Upstream results](upstream.log) recorded 464 passes and two known breakages.

## Replay

Use a disposable container prepared with [setup.sh](../../setup.sh) and [reference.sh](../../reference.sh). Run from the repository root with BOX set to the container name. The pack includes the selected subtree and its descendants only. On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
tree=$(git rev-parse cf39e2b2df82a5c4e0d4a7eb9f9d22955f67681a:experiments)
test "$tree" = 411c67b884274da4d2c5e27aa34fe3b852918eab
pack=$(mktemp)
echo "$tree" | git pack-objects --stdout --revs >"$pack"
cd experiments/blob
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$BOX" tar xf -
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread trees listtree oidcodec treepath largeblob loosewrite largewrite \
  showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite \
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/ancestorpath/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/ancestorpath/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t1503-*sh t1506-*sh t1006-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
