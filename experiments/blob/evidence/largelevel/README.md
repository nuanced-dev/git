# M145 · Write trees from the staged decoder package

Run `python3 /path/to/largelevel/write.py write-tree` at the root of a disposable repository prepared by [M144](../largeadd/README.md). The [recap](demo.mp4) uses the [recorded comparison](checked.log). Starting from the 14 files of experiments/blob/trees at `cf39e2b2df82a5c4e0d4a7eb9f9d22955f67681a`, Git Verified stages each file and writes the package root and its three subtrees. The candidate runs with Git absent from PATH. Pinned Git writes a separate oracle repository.

| Decoder state | Candidate and Git tree ID |
| --- | --- |
| Original, 11,268 bytes | `db01295d56de75de1d40ee8b8cda66a28a5eddf4` |
| Edited, 11,283 bytes | `673001248c2248a56bb1b554656f7a1b5f3aa660` |
| Restored | `db01295d56de75de1d40ee8b8cda66a28a5eddf4` |

## What changed

The [specification](../../largelevel/specs/Lib.antt) starts with a 20-byte stage-zero ID. The [kernel](../../largelevel/src/lib.rt) proves exact acceptance given adequate buffers. It derives lowercase hexadecimal text, checks the loose path and supplied digest, and requires a canonical blob frame. Frames shorter than 10,011 bytes go through M11 with the blob type required. M142 checks the five-digit form through 99,999 payload bytes. The [negative control](negative.log) failed verification when the type check disappeared.

The [host](../../largelevel/write.py) validates every distinct staged blob before calling [M40](../nestedtree/README.md) to group paths and publish tree levels. Trust includes the stable private SHA-1 repository, index packet handling, complete traversal and recursion, hashing, zlib, filesystem, Rust adapters, specification and toolchain. In particular, the host must compute the digest over the observed frame. The [stale digest case](../largeblob/README.md) and [role regressions](../../fixedroles/test.py) remain relevant. Executable identity depends on trusted verdict provenance.

The bounds remain 128 regular entries in a supported v2 index and 9,999 bytes per tree. Tests use a Git-unpacked package. The full repository root, packed reads, concurrent changes and atomic multi-object publication are outside scope. The command prints a tree ID. It does not create a commit or advance a branch.

## Checks

The [combined build](build.log) covered eleven executables. Each tested copy matched its verdict. All 149 input hashes matched the checkout. The [test](../../largelevel/test.py) compared eight write-tree operations with Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`, including binary payloads of 0, 9,999, 10,000, 65,536 and 99,999 bytes. Exit status, printed ID, recursive listing and four raw tree bodies matched each time. Index bytes stayed unchanged.

Wrong object type, length and staged ID were refused. A missing, truncated or modified decoder blob prevented publication before the edited tree was written. Strict fsck passed. The [upstream tests](upstream.log) recorded 180 passes and six skips.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/largelevel/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/largelevel/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t0000-*sh t3100-*sh t3101-*sh t3700-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
