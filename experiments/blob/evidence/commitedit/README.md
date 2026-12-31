# M101 · Verify two exact edits between commits

Reversing the two M92 revisions leaves Git's list of modified paths unchanged. An extra edit inside either file also leaves the same list. The [checker](../../commitedit/src/lib.rt) verifies the contents and direction of the changes on the same source arrays used by [M100](../commitreview/README.md).

## Proof and limits

Given the declared scratch space, the total checker accepts exactly the [specified relation](../../commitedit/specs/Lib.antt). Both complete snapshots must match their supplied commit IDs under M100. The report must consist of two modification rows in order. The [single-byte check](../byteedit/README.md) requires ASCII 1 to become 2 at zero-based byte 557 in `specs/Lib.antt` and 337 in `src/lib.rt`. Every other source byte must agree across the pair.

These offsets are specific to the [M92 package](../../reviewbuild). The check covers a relative change. It establishes neither the meaning of those digits nor the identity of a trusted baseline. An unrelated root with the approved contents passed. The caller still chooses the commits, and ancestry is outside this theorem.

Both sides must have the same ordered literal paths within M100's profile of up to 128 regular files, two path components and 9,999 bytes per supported loose SHA-1 object body. The host supplies the inflated frames and their digests. Filesystem access, hashing, decompression, packet handling, output, specifications and toolchain remain trusted.

## Evidence

The [optimized build](build.log) passed. Moving the implementation offset by one byte [failed the proof](negative.log). The [checked run](checked.log) matched both executables to their full verdicts byte for byte. All 154 input hashes matched, including 145 inputs from the public parent.

The [fixture](../../commitedit/test.py) recreated both eight-file revisions in a disposable repository with Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`. It checked Git's raw modification report for every comparison. M100 and M101 accepted the intended pair. Only M100 accepted the reversal and ten changes involving incorrect digits, neighboring bytes or lengths. M101 also refused a third modified file and six false reports. A missing child commit left output empty.

The [24-second demo](demo.mp4) summarizes the checks. Four [upstream suites](upstream.log) exited successfully with 500 passes and two known Git batch-check breakages.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck twolevel blobguard manifestguard treesources commitlink commits readhead commitdiff/diff.py commitsources manifestdiff addfile indexentry reviewbuild commitreview byteedit commitedit |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/commitedit/check.sh negative
docker exec "$box" bash /rt/rattle/commitedit/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck|twolevel|blobguard|manifestguard|treesources|commitlink|commits|readhead|commitdiff|commitsources|manifestdiff|addfile|indexentry|reviewbuild|commitreview|byteedit|commitedit)/' evidence/commitedit/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3100-ls-tree-restrict.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1006-cat-file.sh` in the test directory.
The [check script](../../commitedit/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
