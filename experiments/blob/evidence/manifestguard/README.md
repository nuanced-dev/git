# M97 · Match every source file to its loose blob

A comparison between two versions can miss a change made to both copies. The [checker](../../manifestguard/src/lib.rt) takes a supplied list of paths and Git IDs, a separate source manifest and an ordered list of loose object witnesses.

## What the proof covers

The [specification](../../manifestguard/specs/Lib.antt) requires 1 to 128 strictly ordered paths within M46's path profile and at most 9,999 bytes per file. At each position the two paths must agree. M60 checks the ID against the fanout path and supplied digest and requires the inflated frame to encode a blob containing those exact source bytes. All three lists must finish together. Shared blobs are allowed. The total checker proves both directions of acceptance.

The host still supplies the path and ID list. Its connection to a specific commit or tree remains unchecked here. The review of the two versions in M96 runs separately. The filesystem, packet parser, decompression, SHA-1 calculation, specifications and toolchain remain trusted. Changing both the frame and source while supplying a stale digest passed. Recomputing that digest made the checker reject the alteration against the original ID.

## Evidence

After an [import ordering error](imports.log), the [optimized build](build.log) passed. Removing the path comparison [broke the proof](negative.log). The [tested executable](checked.log) matched its full verdict byte for byte. All 44 input hashes matched, including 36 from the public parent.

The [fixture](../../manifestguard/test.py) uses Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` in a disposable repository. It compares worktree bytes with Git's recursive tree listings and cat-file output, then checks independently inflated loose objects. Two small snapshots and a 128-file snapshot passed. Both copies of a hidden edit, 18 malformed or misaligned cases and a 129th file were refused. The [24-second demo](demo.mp4) summarizes the recorded checks.

The [upstream tests](upstream.log) recorded 462 passes, four skips for files over 4 GB and two known Git breakages in batch-check. Both suites exited successfully.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile rebuild frames unframe loosepath looseread blobguard manifestguard |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/manifestguard/check.sh negative
docker exec "$box" bash /rt/rattle/manifestguard/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|rebuild|frames|unframe|loosepath|looseread|blobguard|manifestguard)/' evidence/manifestguard/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1006-cat-file.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1007-hash-object.sh` in the test directory.
The [check script](../../manifestguard/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
