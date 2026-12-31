# M84 · Verify every immediate subtree in one batch

Two names can refer to the same tree. Swapping their supplied records preserves the object bytes but breaks the association with the parent. The [checker](../../dircheck/src/lib.rt) now verifies every such association in one Rattle call.

## Scope and trust

The total function accepts exactly the [specified relation](../../dircheck/specs/Lib.antt). M83 checks the ordered directory list against the supplied parent body. For each directory, the verified loop consumes one record with the same raw name and calls M81 with the ID from the parent. The loose path, supplied digest, inflated tree frame and complete child listing must agree. Both lists must end together.

Each tree supports up to 128 entries and a 9,999-byte body. The loop reuses 128 entry slots, a 41-byte path buffer and scratch buffers of at least 10,009 and 10,011 bytes. It checks immediate subtrees, including their listings. It does not open grandchildren or blobs.

The [driver](../../dircheck/dirs.py) checks the root separately with M81 and submits the batch before formatting output. The host remains responsible for retrieving objects, inflating them, computing SHA-1 on each frame, passing the same parent body to both checks and formatting the report. Packet framing, I/O, specifications and the toolchain remain trusted. Unreadable immediate subtrees cause refusal even when Git can list their names from the parent alone.

## Evidence

The [build](build.log) passed. Removing the name comparison [broke the theorem](negative.log). Both [tested executables](checked.log) matched their verdicts. All 68 package input hashes matched locally, including 59 checked against the public parent.

The [disposable repository test](../../dircheck/test.py) matched status and bytes for six `git ls-tree -d -z` comparisons with Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`, including 128 names sharing a subtree. The checker rejected nine invalid batches. Replacing, corrupting or removing the last subtree caused refusal with empty stdout. All 90 [upstream tests](upstream.log) passed on Git.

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
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/dircheck/check.sh negative
docker exec "$box" bash /rt/rattle/dircheck/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck)/' evidence/dircheck/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../dircheck/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
