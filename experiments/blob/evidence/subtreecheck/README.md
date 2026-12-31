# M81 · Check a loose tree against its requested ID

Two sibling directories can each contain a file named `leaf` with different contents. The [checker](../../subtreecheck/src/lib.rt) checks the requested object ID, loose path, supplied digest, inflated tree frame and complete immediate child list together.

## Scope and trust

The total function accepts exactly the [specified relation](../../subtreecheck/specs/Lib.antt). The path must encode the requested lowercase ID and the supplied digest must equal it. The canonical object must have type tree. Every child must match M80 in order, mode, raw name and hexadecimal ID. The caller supplies 128 slots, a 41-byte path buffer and two buffers of at least 10,009 and 10,011 bytes respectively. The body limit is 9,999 bytes.

The host retrieves and inflates the object and computes SHA-1 over the complete frame with Python hashlib. Supplying the requested ID as a digest without hashing the frame would bypass the content check. The proof trusts this computation, Rust input framing, I/O, the specifications and the toolchain. It checks one level. Choosing the expected ID from a parent and walking descendants remain separate steps.

## Evidence

The [build](build.log) passed. Bypassing the type check [broke the theorem](negative.log). The [tested executable](checked.log) matched its verdict. All 45 package input hashes matched locally, including 37 checked against the public parent.

The [disposable repository test](../../subtreecheck/test.py) matched five loose trees against Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`, including a mixed 128-entry tree. The checker rejected a valid sibling substitution, a wrong path, a stale digest, an uppercase ID, a real blob containing identical tree payload bytes, six malformed frames or bodies and four altered listings. All 90 [upstream tests](upstream.log) passed on Git.

[Watch the 24-second recap](demo.mp4).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/subtreecheck/check.sh negative
docker exec "$box" bash /rt/rattle/subtreecheck/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck)/' evidence/subtreecheck/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../subtreecheck/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
