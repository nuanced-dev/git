# M152 · Export the whole staged decoder package

Use a stable, private repository with a fresh output directory and the binaries and adapters from the replay.

```bash
python3 /path/to/largeexport/export.py checkout-index --prefix=out/ --all
```

## What the checker establishes

Given two lists, the [kernel](../../largeexport/src/lib.rt) accepts exactly the [specified relation](../../largeexport/specs/Lib.antt). The source paths must be strictly increasing and literal. Each output must have the corresponding path under `out/` and precisely the supplied bytes. Both lists must end together. The domain includes empty lists, up to 128 entries, and bodies up to 99,999 bytes. Replacing the body comparison with a self-comparison [failed the proof](negative.log).

The [adapter](../../largeexport/export.py) projects the index, reads each loose blob using M142, prepares each target using M151 and checks the path and ID list with M68. The new checker compares source and proposed output manifests before filesystem writes. It cannot detect omissions shared by both supplied manifests alone. Trust includes the index observation, host connections between checks, SHA-1, zlib, packet parsing, filesystem stability, the specifications and toolchain. The [role regressions](../../fixedroles/test.py) remain separate.

Only ordinary stage-zero files in the bounded version 2 SHA-1 profile are supported. The export uses private permissions and raw bytes without filters. An existing output root is refused. A failed filesystem write can leave partial output. This step supplies build inputs. Compiling and exercising the recovered decoder remains separate.

## Comparison

The [test](../../largeexport/test.py) prepares three commits with Git from the trees package at public revision `cf39e2b2df82a5c4e0d4a7eb9f9d22955f67681a`. M150 stages the parent’s decoder while HEAD contains the 11,268-byte original and the working copy contains a separate 17-byte edit. The candidate runs with Git removed from PATH. The [24-second recap](demo.mp4) presents results from the [recorded run](checked.log) at edited timing.

All 14 paths and 46,250 bytes matched both Git’s export and the staged blobs. The exported decoder contained the 11,283-byte edit. The index bytes, HEAD and working edit stayed unchanged. Corrupting the final blob or decoder stopped output before creation. A symlink and a repeat export were refused. Seven manifest changes were rejected, including coordinated reversal and duplication. Tests covered 0, 128 and 129 entries and 9,999, 10,000, 99,999 and 100,000 bytes.

All 15 tested binaries matched their verdicts and 244 source hashes matched the workspace. [Upstream Git](upstream.log) at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed 25 cases with two filesystem-specific skips.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall largeexport |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/largeexport/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/largeexport/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2005-*sh t2006-*sh t2070-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
