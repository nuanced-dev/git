# M120 · Read back an installed index

[Watch the 24-second recap](demo.mp4) · [Specification](../../indexreceipt/specs/Lib.antt) · [Checker](../../indexreceipt/src/lib.rt)

This read-only check answers whether an observed index matches the exact synthetic version 2 file expected for a branch and commit. Git can store additional metadata without changing the staged files. Run this check before commands that rewrite the index.

## Proof and trust

With the declared capacities, acceptance is equivalent to [M119](../branchinstall/README.md) accepting a hypothetical fresh proposal and the complete observed bytes equaling its specified output. The absence argument applies to that hypothetical proposal. The [host](../../indexreceipt/files.py) requires an actual index and supplies the SHA-1 digest it computes over all but the final 20 bytes. The proof covers equality including length and trailer. It makes no claim about which program installed the file.

The profile covers stable private SHA-1 repositories with an attached loose branch, loose objects, up to 128 regular files across two levels and bodies up to 9,999 bytes. File and ref observations, decompression, hashing, packet handling and the toolchain remain trusted. The host rereads the index and refs after checking. These reads do not form an atomic snapshot or rule out intervening changes that were reversed.

## Results

The [build](build.log) passed. Dropping installed byte equality [failed the proof](negative.log). The [initial fixture](fixture-failure.log) compared the entire stat tuple, including access time which reads can change. The revised [test](../../indexreceipt/test.py) compares file contents or symlink target, device, inode, mode, modification time and change time and checks for a leftover lock.

The [checked run](checked.log) matched all three executable copies to their full verdicts. All 200 local input hashes matched, including 192 checked against the queued parent. Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed [153 upstream tests](upstream.log).

Nine fresh M119 installations passed verification and matched Git's synthetic bytes, staged listings and reconstructed tree IDs. The checker refused nine malformed indexes. Git staged a different blob at the same path and recomputed the checksum. The checker rejected it. Git also added a cache-tree extension while preserving the staged entries. That valid index failed the exact comparison as intended. A stale tip, wrong branch, missing index and symlink were refused.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck twolevel indexabletree indexpaths addfile indexsequence indexencode indexrecords indexheader indexentry indexwrite treeindex treeindexwrite indexinstall indexfile treeinstall blobguard manifestguard sourceinstall commits commitlink readhead commitinstall branchtip headref directref branchinstall indexreceipt |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/indexreceipt/check.sh negative
docker exec "$box" bash /rt/rattle/indexreceipt/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck|twolevel|indexabletree|indexpaths|addfile|indexsequence|indexencode|indexrecords|indexheader|indexentry|indexwrite|treeindex|treeindexwrite|indexinstall|indexfile|treeinstall|blobguard|manifestguard|sourceinstall|commits|commitlink|readhead|commitinstall|branchtip|headref|directref|branchinstall|indexreceipt)/' evidence/indexreceipt/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../indexreceipt/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
