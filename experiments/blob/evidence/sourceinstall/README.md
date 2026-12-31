# M117 · Check every loose blob before installing an index

[Watch the 24-second recap](demo.mp4) · [Specification](../../sourceinstall/specs/Lib.antt) · [Decision](../../sourceinstall/src/lib.rt)

The [fixture](../../sourceinstall/test.py) kept the tree and file IDs fixed while removing the last blob, damaging its compressed bytes, replacing it with another blob or putting a tree at its path. M116 installed an index in all four cases. M117 left no index or lock in each case. Missing or unreadable objects fail during host collection. The verified checker handles the supplied inflated frames.

## Proof and trust

With the declared capacities, success is equivalent to [M116](../treeinstall/README.md) acceptance plus complete source coverage. An empty file list requires empty source and frame lists. Otherwise [M97](../manifestguard/README.md) checks the very same ordered file list against the source paths, bodies, fanout names, supplied digests and inflated blob frames. Success returns the exact synthetic index bytes and length. Failure returns length zero.

The [host](../../sourceinstall/files.py) collects the objects before acquiring the exclusive index lock. This checks a snapshot in a private standalone repository. Concurrent removal after collection remains possible. The profile covers up to 128 regular files at most two levels deep with bodies up to 9,999 bytes and no empty subdirectories. File access, inflation, hashing, packet handling, filesystem operations and the toolchain remain trusted. The host requires hard links and cooperative lock ownership. A crash after linking can leave a lock.

## Results

The [build](build.log) passed. Skipping the blob check [failed the proof](negative.log). The [checked run](checked.log) matched all four executable copies to their verdicts byte for byte. All 160 local input hashes matched, including 152 checked against the queued parent.

Seven installations matched Git's complete index bytes, staged listings and reconstructed tree IDs, including an empty root and 128 files. Five altered final witness fields failed with the correct index checksum. The suite also rejected 20 staged or snapshot changes, empty directories, excessive depth or count, existing indexes, symlinks and busy locks. It exercised interrupted writes and a competing file at publication. Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed [126 upstream tests](upstream.log).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck twolevel indexabletree indexpaths addfile indexsequence indexencode indexrecords indexheader indexentry indexwrite treeindex treeindexwrite indexinstall indexfile treeinstall blobguard manifestguard sourceinstall |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/sourceinstall/check.sh negative
docker exec "$box" bash /rt/rattle/sourceinstall/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck|twolevel|indexabletree|indexpaths|addfile|indexsequence|indexencode|indexrecords|indexheader|indexentry|indexwrite|treeindex|treeindexwrite|indexinstall|indexfile|treeinstall|blobguard|manifestguard|sourceinstall)/' evidence/sourceinstall/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../sourceinstall/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
