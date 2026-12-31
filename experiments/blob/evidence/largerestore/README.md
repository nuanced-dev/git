# M150 · Restore a historical decoder to the index

In a private copy of the 14-file decoder package, recover the parent’s edit after a revert. Leave the current branch and a separate working edit alone.

```bash
python3 /path/to/largerestore/restore.py --literal-pathspecs restore --source=HEAD~1 --staged -- src/lib.rt
```

## Contract and trusted inputs

With the stated buffer capacities the [kernel](../../largerestore/src/lib.rt) accepts exactly the [specified relation](../../largerestore/specs/Lib.antt). M66 checks the requested depth and literal path, valid before and after entry lists, the target entry and preservation of other entries. M145 requires the very same 20-byte ID to match a blob frame’s supplied digest and loose path. This excludes deletion. Removing the blob check [failed verification](negative.log).

The [adapter](../../largerestore/restore.py) uses [M149](../ancestorpath/README.md) to select the source and M34 to install a checked proposal under the index lock. Trust includes the host connecting these steps, packet conversion, stable branch and object observations, SHA-1, zlib, filesystem operations, the specifications, toolchain and verdict provenance. Rechecking HEAD cannot make the branch and index one atomic transaction. A false digest supplied by a host remains outside the proof. [Role regressions](../../fixedroles/test.py) remain in place. Distinct executables alone cannot identify the right tool.

Scope is an attached loose SHA-1 branch, canonical HEAD~0 through HEAD~31, one present literal regular file, at most 16 components, supported version 2 indexes with at most 128 entries, 9,999-byte tree and commit bodies and 99,999-byte blobs. A missing source fails closed even where Git would remove the staged entry. This leaves working-file restoration, packed object access and full repository scale open.

## Comparison

The [test](../../largerestore/test.py) uses the real trees package from public commit `cf39e2b2df82a5c4e0d4a7eb9f9d22955f67681a`. Git unpacks the fixture. Separate disposable histories reproduce the original, edit and revert. Candidate commands run with Git removed from PATH. Git provides the oracle and inspects the resulting indexes. We compare staged paths, modes, IDs and trees, excluding stat cache differences.

[Upstream Git](upstream.log) passed 57 cases across t2070, t2072 and t1506. Those tests exercise the pinned reference. The [candidate run](checked.log) compares the supported subset directly. The [24-second recap](demo.mp4) presents recorded results at edited timing.
All 22 tested binaries matched their verdicts and 289 source hashes matched the workspace. The comparison used Git built from `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

| Source | File | Staged bytes | Git and candidate index tree |
| --- | --- | ---: | --- |
| HEAD~1 twice | src/lib.rt | 11,283 | `673001248c2248a56bb1b554656f7a1b5f3aa660` |
| HEAD~2 | src/lib.rt | 11,268 | `db01295d56de75de1d40ee8b8cda66a28a5eddf4` |
| HEAD~0 | BUILD.bazel | 553 | `db01295d56de75de1d40ee8b8cda66a28a5eddf4` |

All four staged listings matched. The decoder working edit and HEAD stayed unchanged. A competing lock, history beyond the root, missing path, directory, missing blob and altered blob each left the original index bytes intact.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/largerestore/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/largerestore/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2070-*sh t2072-*sh t1506-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
