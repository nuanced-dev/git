# M80 · Verify files and directories in Git tree order

A directory named `a` sorts between files `a.c` and `a0`. Git compares the directory as if its name ended in a slash. The [specification](../../treesnapshot/specs/Lib.antt) checks the complete immediate child list in this order, including the directory flag, raw name and lowercase hexadecimal object ID.

## Scope and trust

The [total checker](../../treesnapshot/src/lib.rt) accepts exactly when M6 decodes a canonical tree and all supplied children agree in order, with neither omissions nor extras. M21 converts each raw SHA-1 ID to hex. Callers supply 128 entry slots and at least 9,999 scratch bytes. The profile supports up to 128 entries, 255 bytes per name, 9,999 bytes per body and modes 100644 and 40000. Equal names are forbidden even when other entries separate them.

The proof begins with supplied bytes and typed children. Object retrieval, Rust packet framing, I/O, specifications and the toolchain remain trusted. The checker covers one level. It does not establish whether referenced objects exist, match the declared type or contain the expected descendants.

## Evidence

The [build](build.log) passed. Removing the flag comparison [broke the theorem](negative.log). All 90 [upstream tests](upstream.log) passed with Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

The [test](../../treesnapshot/test.py) compared five Git listings and raw bodies, including raw names and 128 mixed entries in exactly 9,999 bytes. The [tested executable](checked.log) matched its verdict. All 27 package input hashes matched locally, including 19 checked against the public parent. The checker rejected 24 altered snapshots, every proper prefix of the 148-byte example and nine invalid cases including a repeated name separated by another entry.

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
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/treesnapshot/check.sh negative
docker exec "$box" bash /rt/rattle/treesnapshot/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot)/' evidence/treesnapshot/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../treesnapshot/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
