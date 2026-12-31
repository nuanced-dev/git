# M142 · Read the tree decoder from its own repository

Starting at the experiments tree of public history commit `cf39e2b2df82a5c4e0d4a7eb9f9d22955f67681a`, run `python3 largeblob/cli.py --git-dir DIR cat-file blob 411c67b884274da4d2c5e27aa34fe3b852918eab:blob/trees/src/lib.rt`. The reader returned all 11,268 bytes. See the [24-second recap](demo.mp4), [commands](demo.sh) and [transcript](demo.log).

## Proof and trusted inputs

The [checker](../../largeblob/src/lib.rt) implements the [specification](../../largeblob/specs/Lib.antt) for five-digit blob lengths. It checks the requested lowercase ID, fanout path, supplied digest equality and exact canonical header including the decimal length and NUL. Success returns the bytes following that header. The [negative proof control](negative.log) omits digest equality and fails verification. The [build](build.log) covers all three candidates. The [run](checked.log) compares each tested executable with its verdict.

The [adapter](../../largeblob/cli.py) uses M141 for literal path traversal and M11 for small blobs. We trust the starting tree ID, stable loose store, filesystem, Python orchestration, Rust packet adapters, bounded zlib inflation, host SHA-1 computation, toolchain and proof checker. A caller supplying a stale digest can hide a same-length body edit from the kernel. The [first failed assertion](initial.log) exposed that mistaken test expectation. The [regression](../../largeblob/test.py) now records acceptance with a stale digest and refusal after host recomputation. The same executables ran both tests. This provides no authentication. M140's [role tests](../../fixedroles/test.py) remain separate. Correct assignment depends on trusted build and verdict provenance even when executable bytes differ.

## Comparison and remaining gap

Pinned Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` matched all 23 files above 9,999 bytes outside evidence under experiments/blob, the site builder, a small checkout source and 11 binary boundary cases through 99,999 bytes. The reader refused 100,000 bytes, 16 invalid or unsupported frames, altered ID, path or digest and six loose object failures. [Upstream tests](upstream.log) recorded 504 passes, four skips and two known breakages.

Git unpacked the subtree for the test. The reader accepts one zlib stream up to 131,072 compressed bytes. Tree bodies still have a 9,999-byte limit and a restricted mode profile. The 22,092-byte repository root remains out of scope. Reading these sources does not yet stage them or check out the full repository.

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
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread trees listtree oidcodec treepath largeblob |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/largeblob/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/largeblob/check.sh <"$pack"
docker cp evidence/largeblob/demo.sh "$BOX":/tmp/largeblob-demo.sh
docker exec -i "$BOX" bash /tmp/largeblob-demo.sh <"$pack"
```

The [demo script](demo.sh) reuses the checked binaries. For the upstream comparison use the [test helper build](../commit-codec/README.md#replay) and run the following in Git's test directory.

```bash
for f in t1006-*sh t1007-*sh t1503-*sh t1506-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
