# M121 · Check the installed index and exported files together

[Watch the 24-second recap](demo.mp4) · [Specification](../../exportreceipt/specs/Lib.antt) · [Checker](../../exportreceipt/src/lib.rt)

This read-only check asks whether the fresh index and all exported files agree with the same expected branch and commit. It runs before commands such as `write-tree` that may add metadata to the index.

## Proof and trust

Given the declared buffer capacities, acceptance is equivalent to [M120](../indexreceipt/README.md) accepting the observed index and the supplied export matching the very same source list. For nonempty sources, [M69](../stagebuild/README.md) requires the ordered paths with the exact `out/` prefix and unchanged bodies. An empty snapshot requires an empty output list.

The [host](../../exportreceipt/files.py) collects regular files in byte order and refuses symlinks and unsupported entries. The comparison concerns file paths and bytes. Empty directories and file metadata are outside the claim. The host rereads the file list, index and refs after verification. It assumes a stable private repository and export, since those reads cannot establish an atomic snapshot. Directory enumeration, observations, decompression, hashing, packet handling and the toolchain remain trusted.

The profile covers an attached loose branch in a SHA-1 repository with loose objects, a fresh synthetic version 2 index, up to 128 regular files across two levels and bodies up to 9,999 bytes. The fixtures use raw checkout without filters.

## Results

The [optimized build](build.log) passed. Removing the export comparison [failed the proof](negative.log). Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed [163 upstream tests](upstream.log). Two checkout collision tests skipped because the test filesystem lacked case folding and Unicode normalization.

The [checked run](checked.log) matched all seven executable copies to their full verdicts. All 239 local input hashes matched, including 231 checked against the queued parent. The [fixture](../../exportreceipt/test.py) used M119 to install each index and M68 to export the files. Nine snapshots matched independent Git `read-tree HEAD` and `checkout-index --all` runs in separate index and output paths. They included an empty root, raw names, shared subtrees, a merge and 128 files.

Six malformed export lists failed. Missing, symlinked, edited and extra files failed with the original index. A different valid index failed even after the exported file changed to match it. A stale branch tip failed despite identical tree, index and export bytes.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck twolevel indexabletree indexpaths addfile indexsequence indexencode indexrecords indexheader indexentry indexwrite treeindex treeindexwrite indexinstall indexfile treeinstall blobguard manifestguard sourceinstall commits commitlink readhead commitinstall branchtip headref directref branchinstall indexreceipt checkoutfile stagebuild checkoutall indexsnapshot indexlookup exportreceipt |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/exportreceipt/check.sh negative
docker exec "$box" bash /rt/rattle/exportreceipt/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck|twolevel|indexabletree|indexpaths|addfile|indexsequence|indexencode|indexrecords|indexheader|indexentry|indexwrite|treeindex|treeindexwrite|indexinstall|indexfile|treeinstall|blobguard|manifestguard|sourceinstall|commits|commitlink|readhead|commitinstall|branchtip|headref|directref|branchinstall|indexreceipt|checkoutfile|stagebuild|checkoutall|indexsnapshot|indexlookup|exportreceipt)/' evidence/exportreceipt/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../exportreceipt/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
