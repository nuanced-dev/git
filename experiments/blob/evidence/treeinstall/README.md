# M116 · Install a fresh index without overwriting

[Watch the 24-second recap](demo.mp4) · [Specification](../../treeinstall/specs/Lib.antt) · [Decision](../../treeinstall/src/lib.rt)

The [host](../../treeinstall/files.py) prepares a tree proposal in a private standalone repository. Under an exclusive index lock it observes the current index, computes a checksum from the [M115](../treeindexwrite/README.md) draft and asks the new checker for the final bytes. It compares the returned bytes with that draft plus checksum before writing anything to the lock file.

## Proof and trust

Given the declared buffer sizes, including 532,512 bytes for the destination, success requires and suffices for M115 validity and the [M34](../indexinstall/README.md) decision with expected absence. That requires an absent observation with no current bytes and a supported proposed index matching the supplied digest. The parser examines exactly the serialized prefix. Success returns the specified index bytes and length. Failure returns length zero.

This covers two-level trees with up to 128 regular files, including the empty root. The proof trusts the observations and digests. Host object access, inflation, checksum calculation, packet handling, the toolchain and filesystem operations remain outside it. Blob availability is unchecked.

The host flushes the completed lock file and creates a hard link at the index name, so an intervening file prevents installation. This assumes a private directory, cooperative lock ownership and filesystem support for hard links. A crash after linking may leave a lock. A subsequent cleanup or directory sync error can occur after publication.

## Results

The [initial contract](contract-failure.log) passed observation arguments to the byte specification by mistake. The [corrected build](build.log) passed. Ignoring the installation decision [failed the proof](negative.log). The [first test harness](fixture-failure.log) omitted the standalone M114 executable. The corrected [check script](../../treeinstall/check.sh) stages all three executables.

The [checked run](checked.log) matched all three tested binaries to their full verdicts. All 144 local input hashes matched, including 136 checked against the queued parent. Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed [126 upstream tests](upstream.log).

The [disposable fixture](../../treeinstall/test.py) installed seven indexes byte-identical to Git, including an empty root and 128 paths. Each matched Git's staged listing and reproduced its tree ID. Identical retries preserved the original inode and bytes. Tests rejected 20 altered proposals, five empty-directory variants, a third level, excess files, inconsistent observations and wrong digests. Lock contention, symlinks, an injected write error, a competing file created just before linking and late tree corruption all left the destination absent or the competing file intact.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck twolevel indexabletree indexpaths addfile indexsequence indexencode indexrecords indexheader indexentry indexwrite treeindex treeindexwrite indexinstall indexfile treeinstall |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/treeinstall/check.sh negative
docker exec "$box" bash /rt/rattle/treeinstall/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck|twolevel|indexabletree|indexpaths|addfile|indexsequence|indexencode|indexrecords|indexheader|indexentry|indexwrite|treeindex|treeindexwrite|indexinstall|indexfile|treeinstall)/' evidence/treeinstall/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../treeinstall/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
