# M82 · Follow a directory from parent to child

Two sibling directories can each have a valid listing and a file named `leaf`. The [checker](../../treeedge/src/lib.rt) accepts only the subtree whose ID the parent records under the requested raw name.

## Scope and trust

The total function accepts exactly the [specified relation](../../treeedge/specs/Lib.antt). M80 validates the complete parent listing against the supplied body, including uniqueness of names. The recursive lookup requires a directory and exact hexadecimal ID at the matching name. M81 verifies the child loose path, supplied digest, tree frame and immediate listing under that same ID.

Each tree supports 128 entries and a 9,999-byte body. Callers provide two 128-entry arrays, a 41-byte path buffer and scratch buffers of at least 10,009 and 10,011 bytes. The proof covers one directory component. Selection of the parent body, object retrieval, decompression, SHA-1 computation over the inflated child frame, Rust input framing, I/O, specifications and the toolchain remain trusted. Descendants require separate checks.

## Evidence

The [build](build.log) passed. Ignoring the ID recorded by the parent [broke the theorem](negative.log). The [tested executable](checked.log) matched its verdict. All 50 package input hashes matched locally, including 42 checked against the public parent.

The [disposable repository test](../../treeedge/test.py) matched six directory lookups with Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`, including shared subtrees, raw names and the final entry of a 128-entry tree. The checker rejected 13 invalid requests, including two internally consistent sibling swaps, a forged parent listing and a file entry carrying the right ID. All 128 [upstream tests](upstream.log) passed on Git.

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
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck treeedge |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/treeedge/check.sh negative
docker exec "$box" bash /rt/rattle/treeedge/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|treeedge)/' evidence/treeedge/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh` in the test directory.
The [check script](../../treeedge/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
