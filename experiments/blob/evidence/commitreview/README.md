# M100 · Check which files changed between two commits

A reviewer sees two modified paths. Did a third file also change? The [checker](../../commitreview/src/lib.rt) verifies the complete source bytes under each supplied commit ID and checks the proposed report against those same bytes.

## Proof and limits

Given the declared scratch space, the total checker accepts exactly the [specified relation](../../commitreview/specs/Lib.antt). Both [M99 snapshots](../commitsources/README.md) must pass. [M93](../manifestdiff/README.md) requires identical ordered literal paths on both sides and consumes one M, NUL, raw path and NUL for each unequal pair of file bodies. Equal files consume nothing. No trailing bytes may remain.

This covers modifications to 1–128 regular files with the same paths, up to two path components and supported loose SHA-1 objects with bodies up to 9,999 bytes. Additions, deletions and renames are outside scope. A modification report is symmetric. Reversing the commits leaves the same paths, and edits within an already modified file can leave the report unchanged.

The caller selects the two commits. Ancestry and the intended direction of edits remain separate questions. The host handles the filesystem, inflation, hashing, packet parsing and output. Each supplied digest must be computed over its actual frame. The proof also relies on the specifications and toolchain. The [reader](../../commitreview/files.py) returns the proposed report only after the complete check.

## Evidence

After correcting a [multiline contract formatting error](format.log), the [optimized build](build.log) passed. Skipping the report check [failed the theorem](negative.log). The [checked run](checked.log) matched the tested executable to its full verdict byte for byte. All 143 source hashes matched, including 134 inputs from the public parent.

The [fixture](../../commitreview/test.py) recreated the two eight-file M92 revisions in a disposable repository and ran six comparisons against Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` using `diff --no-renames --name-status -z`. Both directions, self-comparison, two comparisons involving a third edit and a binary change under a raw filename matched.

Nine false reports, an omitted edit to main.rs, matching hidden edits to both proposed sources and three complete snapshot substitutions failed. A missing second commit left output empty. The [24-second demo](demo.mp4) summarizes those checks. Four [upstream suites](upstream.log) exited successfully with 500 passes and two known Git batch-check breakages.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck twolevel blobguard manifestguard treesources commitlink commits readhead commitdiff/diff.py commitsources manifestdiff addfile indexentry reviewbuild commitreview |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/commitreview/check.sh negative
docker exec "$box" bash /rt/rattle/commitreview/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck|twolevel|blobguard|manifestguard|treesources|commitlink|commits|readhead|commitdiff|commitsources|manifestdiff|addfile|indexentry|reviewbuild|commitreview)/' evidence/commitreview/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3100-ls-tree-restrict.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1006-cat-file.sh` in the test directory.
The [check script](../../commitreview/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
