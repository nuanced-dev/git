# M147 · Advance an attached branch from staged decoder edits

In an isolated SHA-1 test repository with symbolic HEAD pointing to refs/heads/main, `python3 /path/to/stagedbranch/publish.py main -m "Import tree decoder"` creates the loose branch and prints its tip. Subsequent invocations use the observed tip as the single parent. The [24-second recap](demo.mp4) uses the [recorded comparison](checked.log).

The [test](../../stagedbranch/test.py) stages all 14 files of experiments/blob/trees from public commit `cf39e2b2df82a5c4e0d4a7eb9f9d22955f67681a` and creates new history in disposable repositories. Git Verified writes the staged tree and commit, reads the stored commit back and conditionally installs the branch line. Pinned Git runs commit in a separate repository using the same fixed test identity and timestamp.

| Snapshot | HEAD in both repositories |
| --- | --- |
| Original | `1af10b580cb4bc582e384947442b6d55d998e6a5` |
| Edit src/lib.rt | `7d824398dad3c844ea490c263640047a510ab24c` |
| Restore original tree | `80ba0df3ccfe1476577c3d10a454a68ea09b594e` |

## Proof and trust

The [kernel](../../stagedbranch/src/lib.rt) proves [acceptance in both directions](../../stagedbranch/specs/Lib.antt) and exact output with 9,999 scratch bytes and 41 output bytes. Both ID lines must be canonical. M44 checks symbolic HEAD, branch, expected parent, observed old value, commit type, staged tree and parent fields. Substituting the commit ID for the tree ID [failed verification](negative.log).

The [adapter](../../stagedbranch/publish.py) trusts stable symbolic HEAD and index throughout. It observes the branch again before publication and rechecks the old ID under the loose branch lock. This cannot detect changes away and back. An unsuccessful attempt can leave loose objects. Use only private standalone files-backend repositories without packed refs or logs. Hashing, compression, filesystem, subprocess orchestration, binding IDs to observed bytes, packet adapters, specification, toolchain and verdict provenance remain trusted. The [role regressions](../fixedroles/test.py) remain in place. The fixed test identities provide no authentication.

## Checks and remaining gap

The [combined build](build.log) covered 16 candidates. Tested copies matched their verdicts and 203 source hashes matched the checkout. With Git absent from the candidate PATH, the resulting IDs, bodies, parent order and recursive listings matched Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`. The index and symbolic HEAD stayed byte-identical during publication. Only src/lib.rt changed. Strict fsck passed. The tests refused six invalid decisions, wrong branch, detached HEAD, oversized body, damaged or missing blobs and a competing lock. [Upstream tests](upstream.log) recorded 369 passes and ten skips.

Git supplied the source package and verified HEAD:src/lib.rt after each update. Reading that larger file directly through the candidate's own symbolic HEAD remains the next step. The full repository root is still outside the supported tree profile.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/stagedbranch/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/stagedbranch/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t1400-*sh t1100-*sh t3700-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
