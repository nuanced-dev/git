# M124 · Check files recovered from an ancestor

The [fixture](../../ancestorreceipt/test.py) creates a merge, its first parent and a root with identical paths. One binary file changes at each revision. A valid index and export for the wrong revision can agree with each other and with a replacement manifest.

## Proof and trust

With the declared capacities, the [total checker](../../ancestorreceipt/src/lib.rt) accepts exactly the [specified conjunction](../../ancestorreceipt/specs/Lib.antt). M105 checks that symbolic HEAD and the loose branch point to the expected tip. [M123](../ancestorinstall/README.md) uses that tip and the requested depth to verify first-parent selection and produce a fresh index proposal. The checker compares the entire observed index to that proposal. M69 and M46 compare the same committed sources with the exported files under `out/` and the caller's expected package.

The [host](../../ancestorreceipt/files.py) reads the index, refs and exported files again after verification. These observations require a stable private repository. They cannot establish an atomic snapshot or prove which process created the files. The caller supplies the branch, tip, depth and trusted manifest. Filesystem reads, inflation, digests, packet handling, specifications and toolchain remain trusted.

The profile covers depths 0 through 31, a short attached branch, supported loose SHA-1 objects with bodies up to 9,999 bytes, and 1 to 128 regular files with at most two path components. The synthetic version 2 index excludes extensions. Verify before Git adds a cache tree.

## Evidence

The [build](build.log) passed. Bypassing the branch check [failed the proof](negative.log). Nine [upstream suites](upstream.log) passed 163 tests with two filesystem-specific skips at Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

The [checked run](checked.log) matched seven executables to their verdicts and all 254 local input hashes, including 247 checked against the queued parent. At depths 0, 1 and 2, the staged listings and exports matched Git. Each index also matched a fresh Git index populated from the recursive tree listing byte for byte.

All ten swaps failed, including coordinated replacement of the index, export and manifest. Each coordinated replacement passed at its own depth. The checker refused a different branch at the same tip, detached HEAD, a stale tip, a missing exported file and a Git cache-tree extension. The [24-second demo](demo.mp4) recaps the results.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck twolevel indexabletree indexpaths addfile indexsequence indexencode indexrecords indexheader indexentry indexwrite treeindex treeindexwrite indexinstall indexfile treeinstall blobguard manifestguard sourceinstall commits commitlink readhead commitinstall branchtip headref directref branchinstall indexreceipt checkoutfile stagebuild checkoutall indexsnapshot indexlookup ancestor chaincheck ancestorinstall exportreceipt ancestorreceipt |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/ancestorreceipt/check.sh negative
docker exec "$box" bash /rt/rattle/ancestorreceipt/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck|twolevel|indexabletree|indexpaths|addfile|indexsequence|indexencode|indexrecords|indexheader|indexentry|indexwrite|treeindex|treeindexwrite|indexinstall|indexfile|treeinstall|blobguard|manifestguard|sourceinstall|commits|commitlink|readhead|commitinstall|branchtip|headref|directref|branchinstall|indexreceipt|checkoutfile|stagebuild|checkoutall|indexsnapshot|indexlookup|ancestor|chaincheck|ancestorinstall|ancestorreceipt)/' evidence/ancestorreceipt/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../ancestorreceipt/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
