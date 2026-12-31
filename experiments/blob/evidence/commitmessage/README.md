# M108 · Check the exact commit message

The [checker](../../commitmessage/src/lib.rt) compares the complete message, including spaces and final line endings. An empty message is valid. No decoding, trimming or newline conversion occurs.

## Proof and trust

Given 41 bytes for the expected path, at least 10,009 scratch bytes and at least 10,011 output bytes, the total function accepts exactly the [specified relation](../../commitmessage/specs/Lib.antt). M11 checks agreement between the requested ID, fanout path and supplied digest and checks the inflated frame. The kind must be commit. M7 must decode the body within its profile and serialize it back exactly. The last field must equal the expected bytes.

The scope includes canonical tree, zero to two parent, author and committer lines, a blank separator and a NUL-free message. The entire body is limited to 9,999 bytes. The host supplies the expected message and computes the digest over the inflated frame. The proof trusts those inputs, filesystem access, decompression, hashing, Rust packet handling and the toolchain. It does not authenticate authors or check the referenced tree and parents.

## Evidence

The [first build](capacity.log) left the caller's buffer lengths unproved. Explicit capacity checks resolved that obligation in the [optimized build](build.log). The [upstream tests](upstream.log) passed all 43 cases on Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

The [negative control](negative.log) removed the comparison and failed the proof. The [checked run](checked.log) matched the restored executable to its full verdict byte for byte. All 33 local input hashes matched, including 26 verified against the queued parent.

The [fixture](../../commitmessage/test.py) created eight Git commits with identical headers. Comparing each against all eight messages yielded eight exact matches and 56 refusals. Git also returned the raw bytes for four literal fixtures. The checker accepted bytes 1 through 255 and a 9,999-byte body. It refused an embedded NUL, a 10,000-byte body, a wrong ID, a tree, truncation, an invalid path or digest and an extra byte. The [24-second recap](demo.mp4) shows the results.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath commits frames unframe looseread commitmessage |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/commitmessage/check.sh negative
docker exec "$box" bash /rt/rattle/commitmessage/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|commits|frames|unframe|looseread|commitmessage)/' evidence/commitmessage/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1100-commit-tree-options.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh` in the test directory.
The [check script](../../commitmessage/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
