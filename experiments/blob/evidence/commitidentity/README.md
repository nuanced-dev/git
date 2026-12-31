# M110 · Check both recorded identities

[Watch the 24-second recap](demo.mp4) · [Specification](../../commitidentity/specs/Lib.antt) · [Checker](../../commitidentity/src/lib.rt) · [Proof](../../commitidentity/proofs/Lib.antt)

## Scope and trust

Given a 41-byte path buffer and scratch and output buffers of at least 10,009 and 10,011 bytes respectively, the total checker accepts exactly when M11 validates the supplied loose frame and ID, path and digest relation, the kind is commit, M7 decodes and reproduces the supported body exactly, and the two recorded values equal their expected bytes in their respective roles.

Each value excludes the field label and terminating LF. It includes the timestamp and zone when present. The checker treats each value as 1–255 bytes without NUL or LF. It does not parse dates, validate email syntax or authenticate either person. The commit body limit is 9,999 bytes. The caller chooses the expectations. The host supplies the digest of the inflated frame. Hashing, file access, decompression, packet handling and the toolchain remain trusted.

## Results

The [optimized build](build.log) passed. Removing the committer comparison [failed the proof](negative.log). The [checked run](checked.log) matched the executable to its full verdict byte for byte. All 33 local input hashes matched, including 26 verified against the queued parent.

The [disposable fixture](../../commitidentity/test.py) created ten commits with the same tree, parent and message using Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`. Git returned the expected bytes for each. All ten exact pairs passed and all 90 mismatches failed, including swaps and changes to either name, email, timestamp or zone. Literal one-byte and 255-byte fields passed. Empty, oversized, NUL and newline cases failed, as did six object or packet mutations. Three [upstream suites](upstream.log) passed all 48 tests.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath commits frames unframe looseread commitidentity |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/commitidentity/check.sh negative
docker exec "$box" bash /rt/rattle/commitidentity/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|commits|frames|unframe|looseread|commitidentity)/' evidence/commitidentity/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1100-commit-tree-options.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t7518-ident-corner-cases.sh` in the test directory.
The [check script](../../commitidentity/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
