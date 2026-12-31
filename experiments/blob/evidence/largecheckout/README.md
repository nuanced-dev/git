# M151 · Export a staged decoder into a fresh directory

Run in a private, stable repository with the checked binaries and adapters from the replay.

```bash
python3 /path/to/largecheckout/export.py checkout-index --prefix=out/ -- src/lib.rt
```

The [24-second recap](demo.mp4) presents the [recorded comparison](checked.log) at edited timing. The [test](../../largecheckout/test.py) uses Git to prepare three commits from the public 14-file trees package at `cf39e2b2df82a5c4e0d4a7eb9f9d22955f67681a`. [M150](../largerestore/README.md) stages the parent version while a separate working edit remains. The candidate runs without Git on PATH.

| Decoder version | Bytes |
| --- | ---: |
| HEAD | 11,268 |
| Staged from HEAD~1 | 11,283 |
| Working file | 17 |
| Candidate and Git exports | 11,283 |

The exports matched byte for byte. The index, HEAD and working edit stayed unchanged. Binary samples of 0, 9,999, 10,000 and 99,999 bytes matched too. Git exported 100,000 bytes where the candidate refused before creating output. The candidate also refused an existing export, a symlink at the output root, path traversal, an absent path and missing or altered blobs.

## Proof and boundaries

With exact buffer capacities the [kernel](../../largecheckout/src/lib.rt) proves acceptance precisely for [supported paths and lengths](../../largecheckout/specs/Lib.antt), and on success returns the literal path prefixed by `out/` and the unchanged supplied body. Changing the slash to a dot [failed verification](negative.log). All 13 tested binaries matched their verdicts and 226 input hashes matched the workspace. [Upstream Git](upstream.log) at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed 25 cases and skipped two filesystem collision cases.

The [adapter](../../largecheckout/export.py) connects checked index selection and loose blob reading to output preparation. Trust includes those host connections, stable observations, packet conversion, SHA-1, zlib, filesystem operations, specifications and toolchain. A failed OS write can leave partial output. The [role regressions](../../fixedroles/test.py) remain separate.

This supports one stage-zero regular file, a version 2 SHA-1 index in the bounded profile, raw bytes without filters and a new private output directory. It does not reproduce Git permissions or support merging into existing directories. Exporting the entire package in one command remains open.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/largecheckout/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/largecheckout/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2005-*sh t2006-*sh t2070-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
