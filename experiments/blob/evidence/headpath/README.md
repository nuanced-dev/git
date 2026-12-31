# M148 · Read committed files through HEAD

From a private SHA-1 repository with an attached loose branch, run the following with the checked binaries beside their adapters.

```bash
python3 /path/to/headpath/cli.py rev-parse --verify HEAD:src/lib.rt
python3 /path/to/headpath/cli.py cat-file blob HEAD:src/lib.rt
```

The [recap](demo.mp4) uses the [comparison log](checked.log). The [test](../../headpath/test.py) stages the real 14-file decoder package from experiments/blob/trees at public commit `cf39e2b2df82a5c4e0d4a7eb9f9d22955f67681a`. It creates a disposable history using [M147](../stagedbranch/README.md). With a comment staged and different text in the worktree, the reader still returned the original 11,268 committed bytes. The next commit changed the read to 11,283 bytes. Restoring the original file restored its blob ID.

## Proof and trust

The [kernel](../../headpath/src/lib.rt) proves exact [acceptance](../../headpath/specs/Lib.antt) and the selected root tree ID with adequate buffers. The observed HEAD must name the supplied short branch. The canonical loose ref and the verified commit frame must refer to the same tip. The [negative control](negative.log) dropped the branch check and failed verification.

The [host](../../headpath/cli.py) ties file observations to paths, runs [literal tree lookup](../treepath/README.md) for each component and uses [bounded blob reads](../largeblob/README.md) for content. It checks HEAD and the ref again before output. This assumes stable files and cannot detect a change away and back. Trusted inputs include the SHA-1 digest computed over each frame, zlib output, filesystem observations, traversal and subprocess orchestration, Rust adapters, specifications, toolchain and verdict provenance. Prior [role regressions](../fixedroles/test.py) remain separate.

Only attached HEAD, supported loose refs, up to 16 literal components, restricted tree modes, tree and commit bodies through 9,999 bytes and blobs through 99,999 bytes are supported. Git supplied the unpacked source package. Ancestor expressions, packed reads and the full repository root remain outside this operation.

## Checks

One [combined build](build.log) covered 19 candidates. Each tested executable matched its verdict, and 235 source hashes matched the checkout. Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` and the candidate agreed on exit status and stdout for 21 successful lookups across three commits. Each revision included ID and content queries for three files plus the src directory ID. Additional tests covered a divergent index and worktree, unborn branch, missing path, detached HEAD, directory requested as a blob, stale tip, branch mismatch and truncated commit. Strict fsck passed. [Upstream tests](upstream.log) recorded 464 passes and two known breakages.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink headpath |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/headpath/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/headpath/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t1006-*sh t1503-*sh t1506-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
