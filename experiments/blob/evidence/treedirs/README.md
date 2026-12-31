# M83 · Check every immediate directory in order

Two directory names can refer to the same subtree. The [checker](../../treedirs/src/lib.rt) requires both names, each in its original position among the directories. It skips regular files.

## Scope and trust

The total function accepts exactly the [specified relation](../../treedirs/specs/Lib.antt). M80 checks the full listing against the parent body. The recursive comparison then requires every directory name and hexadecimal ID in order, with no extras. Callers provide 128 entry slots and at least 9,999 scratch bytes. The proof covers this projection for one supported tree.

The [Python driver](../../treedirs/dirs.py) loads the loose root, calls M81, checks the projection and invokes M82 once per directory before formatting any output. It requires readable, valid immediate subtrees even when Git can list names from the parent alone. It stops before checking grandchildren or blobs. Object retrieval, inflation, SHA-1 computation, packet framing, iteration over subtrees, output formatting, I/O, specifications and the toolchain remain trusted.

## Evidence

The [build](build.log) passed. Skipping directory ID equality [broke the theorem](negative.log). All three [tested executables](checked.log) matched their verdicts. All 68 package input hashes matched locally, including 59 checked against the public parent.

The [disposable repository test](../../treedirs/test.py) matched status and bytes for five `git ls-tree -d -z` comparisons with Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`. The kernel accepted 128 names sharing a subtree and rejected nine altered projections. Replacing, corrupting or removing the last subtree caused the driver to refuse the report with empty stdout. All 90 [upstream tests](upstream.log) passed on Git.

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
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck treeedge rebuild showfile treedirs |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/treedirs/check.sh negative
docker exec "$box" bash /rt/rattle/treedirs/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|treeedge|rebuild|showfile|treedirs)/' evidence/treedirs/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../treedirs/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
