# M95 · Verify a directed byte change

Two Git name-status reports can list exactly the same files even when one revision contains extra edits. The [fixture](../../byteedit/test.py) commits the two M92 source files with the version change, then creates a separate revision that also replaces each final newline with an exclamation mark. The checker accepts only the requested edits.

## Scope and trust

The [total predicate](../../byteedit/src/lib.rt) accepts exactly the [specified relation](../../byteedit/specs/Lib.antt). Both bodies have the same length up to 9,999 bytes. The zero-based offset must exist. The two requested bytes must differ and appear in the specified order at that offset. All preceding and following bytes must match.

The caller selects the two bodies, offset and expected bytes. This proof checks the contents of one pair. It does not authenticate the revisions, select a file or interpret source syntax. The packet decoder, I/O, specifications and toolchain remain trusted. The [executable](../../byteedit/main.rs) reads a big-endian 16-bit offset, two byte values, a big-endian 16-bit old length, the old bytes and the remaining new bytes. Exit 0 means accepted and 2 means refused.

## Evidence

The [optimized build](build.log) passed. Skipping suffix equality [failed the theorem](negative.log). The [tested executable](checked.log) matched its verdict. All ten package and fixture hashes matched locally, including both M92 inputs checked against the public parent.

Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` returned the committed bytes through `cat-file blob`. The version digit changed from ASCII 1 to 2 at byte 557 in `specs/Lib.antt` and 337 in `src/lib.rt`. Both files passed. Reversal, extra edits on either side, an incorrect offset and incorrect byte values failed. Six binary changes passed at the size limit and seven invalid requests failed. Git passed 463 [upstream tests](upstream.log) with two known t1006 breakages involving `--batch-check` and `%(rest)`.

[Watch the 24-second recap](demo.mp4).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - reviewbuild/src/lib.rt reviewbuild/specs/Lib.antt byteedit |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/byteedit/check.sh negative
docker exec "$box" bash /rt/rattle/byteedit/check.sh
grep -E '^[0-9a-f]{64}  (reviewbuild|byteedit)/' evidence/byteedit/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1006-cat-file.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh` in the test directory.
The [check script](../../byteedit/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
