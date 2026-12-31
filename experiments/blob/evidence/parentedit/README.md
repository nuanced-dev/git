# M102 · Verify the edited commit has one expected parent

Two commits can contain identical files and have different histories. This [checker](../../parentedit/src/lib.rt) requires the earlier commit ID to be the only parent recorded in the edited commit.

## Proof and limits

Given the declared scratch space, the total checker accepts exactly the [specified relation](../../parentedit/specs/Lib.antt). [M101](../commitedit/README.md) validates both snapshots, the modification report and the two directed version edits. The checker uses the same child frame to verify the loose object and decode its commit body. Its first parent must equal the validated baseline ID and its second parent field must be empty. The supported commit profile has at most two parents.

This tests a specific relative change in the M92 package. The caller chooses the baseline and child. The proof establishes a direct link between them, leaving branch membership, baseline approval and earlier history outside scope. The profile allows up to 128 regular files with identical ordered paths, at most two path components and supported loose SHA-1 object bodies up to 9,999 bytes. The host supplies the inflated frames and their digests. Hashing, filesystem access, compression, packet handling, output, specifications and toolchain remain trusted.

## Evidence

The [optimized build](build.log) passed. Ignoring a second parent [failed the proof](negative.log). Both executables in the [checked run](checked.log) matched their full verdicts byte for byte. All 159 input hashes matched, including 150 inputs from the public parent.

The [fixture](../../parentedit/test.py) checked seven pairs against Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` using `rev-list --parents -1` and `diff --no-renames --name-status -z` in a disposable repository. All seven had the same approved edits. M101 accepted all seven. M102 accepted the two direct single-parent pairs and rejected a root, a different parent with identical files, both merge orders and a skipped generation. Supplying the direct parent made the last child pass.

A reversal, extra edit and three malformed reports failed. Removing the child object left output empty. The [24-second demo](demo.mp4) summarizes the history checks. All 116 [upstream tests](upstream.log) passed.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck twolevel blobguard manifestguard treesources commitlink commits readhead commitdiff/diff.py commitsources manifestdiff addfile indexentry reviewbuild commitreview byteedit commitedit parentedit |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/parentedit/check.sh negative
docker exec "$box" bash /rt/rattle/parentedit/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck|twolevel|blobguard|manifestguard|treesources|commitlink|commits|readhead|commitdiff|commitsources|manifestdiff|addfile|indexentry|reviewbuild|commitreview|byteedit|commitedit|parentedit)/' evidence/parentedit/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3100-ls-tree-restrict.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh` in the test directory.
The [check script](../../parentedit/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
