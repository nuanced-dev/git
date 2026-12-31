# M141 · Read Git Verified source files by path

[Watch the 24-second walkthrough](demo.mp4) or read the [captured commands and output](demo.log). Starting from the real `experiments` tree of commit `cf39e2b2df82a5c4e0d4a7eb9f9d22955f67681a`, the candidate resolved `blob/checkoutall/src/lib.rt` to `9a71213ba373bae01780b04b3432aa3cb5293214` and returned all 1,402 bytes. Both results matched Git. The candidate ran with Git absent from PATH and no checked-out source files.

## What changed

The [specification](../../treepath/specs/Lib.antt) covers one literal component. The [kernel](../../treepath/src/lib.rt) validates the entire tree before searching. Success is equivalent to a canonical tree with a matching name. Success returns the entry's directory flag and its exact lowercase hexadecimal object ID. The [termination measure](../../treepath/proofs/Invariants.antt) decreases with the remaining entries. Flipping the flag [failed the proof](negative.log). The restored [build](build.log) passed.

The decoder accepts bodies up to 9,999 bytes, with regular mode 100644 or directory mode 40000 and names of 1–255 bytes. Even a minimal directory entry occupies 28 bytes. The caller provides 357 slots, 9,999 scratch bytes and 40 output bytes. This avoids the 128-entry limit of the earlier snapshot checker. The [binary interface](../../treepath/main.rs) takes a one-byte name length, the name and the tree body.

## Results and limits

- The [run](checked.log) compared stdout and exit status with Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`. It checked the first, middle and last entries of the 154-entry source directory and 169-entry evidence directory. It read every file in checkoutall and checked all nine IDs, plus four other repository files. Both tested binaries matched their verdicts. All 47 input hashes matched, including 38 from the preceding public tree.
- The [tests](../../treepath/test.py) exercise missing names, prefixes, a non-directory intermediate step, a raw binary name, invalid trees with an apparent match, and absent or substituted blobs. The [11 upstream suites](upstream.log) ran against pinned Git with 714 passes, four expensive-test skips and three documented known breakages.
- The [driver](../../treepath/cli.py) implements a subset of `rev-parse --verify TREE:path` and `cat-file blob TREE:path` for up to 16 nonempty literal components excluding dot and dot-dot. The host splits the path, chains the component checks and invokes the [loose reader](../../looseread/read.py). The proof covers each lookup. It assumes the specification and toolchain. The starting tree, stable object store, host orchestration, packet parsing, file I/O, zlib and hashing remain trusted.
- Git supplied and unpacked the subtree for the test. The candidate cannot yet start from this repository's commit or packed store. Its root tree is 22,092 bytes with 565 entries and additional modes. The candidate found the ID of `blob/trees/src/lib.rt` but refused its 11,268-byte body without partial output. Extending blob reads to five-digit sizes would also cover the other 22 files above the limit in this revision's `experiments/blob` outside evidence.
- [M140's negative cases](../../fixedroles/test.py) remain intact. A wrongly labeled executable with the same wrong verdict still passes that check. Distinct bytes alone cannot establish role assignment. This read operation has no dependency on that fixture policy.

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
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread trees listtree oidcodec treepath |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/treepath/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/treepath/check.sh <"$pack"
docker cp evidence/treepath/demo.sh "$BOX":/tmp/treepath-demo.sh
docker exec -i "$BOX" bash /tmp/treepath-demo.sh <"$pack"
```

The [demo script](demo.sh) reuses the checked binaries. For the upstream comparison use the [test helper build](../commit-codec/README.md#replay) and run the following in Git's test directory.

```bash
for f in t1006-*sh t1007-*sh t1500-*sh t1503-*sh t1506-*sh t310[0-5]-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
