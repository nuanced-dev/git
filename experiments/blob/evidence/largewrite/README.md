# M143 · Write the edited tree decoder

The [demo](demo.mp4) follows the [replay script](demo.sh) and [transcript](demo.log). M142 recovers the real 11,268-byte tree decoder from the experiments tree of commit `cf39e2b2df82a5c4e0d4a7eb9f9d22955f67681a`. After appending a comment, run `python3 largewrite/cli.py --git-dir dest/.git hash-object -w --stdin <edited.rt` in a private SHA-1 repository. Git read the 11,283 bytes under `8a46023c8f2f2d80f8932ba10d1533c7704ade89`. The index remained absent. Staging the edited path still needs a separate operation.

## Proof and trust

The [specification](../../largewrite/specs/Lib.antt) uses M1 below 10,000 bytes and M142's canonical five-digit header followed by the unchanged body through 99,999. With 100,010 bytes of output space the [kernel](../../largewrite/src/lib.rt) proves both cases and returns an empty slice for larger input. Equal frames give equal results under any supplied hash function. The [negative control](negative.log) changes the leading decimal digit and fails proof. The [combined build](build.log) covers four candidates. The [run](checked.log) compares each tested executable against its verdict.

We trust the specification, compiler and proof checker, Rust I/O, Python orchestration, standard SHA-1 and zlib, and stable private filesystem. The [adapter](../../largewrite/cli.py) asks M11 for the fanout path, reuses the exclusive temporary file and no-replace link from loosewrite, and compares the inflated file against the full frame before printing the ID. Filesystem behavior, crash recovery and concurrent changes are outside the proof. Input is raw stdin without filters. No packed storage or authentication is claimed. The [digest regression](../largeblob/initial.log) and [role regressions](../../fixedroles/test.py) remain in place. Verdict provenance and its role mapping remain trusted.

## Compatibility

The [tests](../../largewrite/test.py) use separate disposable stores and pinned Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`. All 23 oversized non-evidence files under experiments/blob, the edit and 18 binary and decimal boundary cases matched Git's successful exit, stdout and inflated bytes. Git and M142 both recovered the bodies. Repeat writes preserved the inode. Strict fsck passed. Oversized input, conflicting contents, truncation, trailing data and a dangling symlink were refused under the local policy. [Upstream results](upstream.log) include 462 passes, four skips and two known breakages.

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
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread trees listtree oidcodec treepath largeblob loosewrite largewrite |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/largewrite/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/largewrite/check.sh <"$pack"
docker cp evidence/largewrite/demo.sh "$BOX":/tmp/largewrite-demo.sh
docker exec -i "$BOX" bash /tmp/largewrite-demo.sh <"$pack"
```

The [demo script](demo.sh) reuses the checked binaries. For the upstream comparison use the [test helper build](../commit-codec/README.md#replay) and run the following in Git's test directory.

```bash
for f in t1006-*sh t1007-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
