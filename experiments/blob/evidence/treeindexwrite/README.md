# M115 · Write a complete index from checked tree entries

[Watch the 24-second recap](demo.mp4) · [Specification](../../treeindexwrite/specs/Lib.antt) · [Serializer](../../treeindexwrite/src/lib.rt)

The same staged entries now pass through [tree validation](../treeindex/README.md) and [index serialization](../indexwrite/README.md). Given the declared capacities, including a destination of at least 532,512 bytes, the total function succeeds exactly when the snapshot and staged entries agree under M114 and the M33 input is valid. Success returns the exact length and bytes of the version 2 DIRC header, synthetic stage-zero records and supplied 20-byte checksum. Failure returns length zero.

The profile covers an empty root or up to 128 regular files across the root and immediate nonempty directories. The [host](../../treeindexwrite/files.py) runs the checker with a zero trailer, hashes the prefix, then requests the final index and checks that only the trailer changed. A marker test confirms that the kernel copies the supplied checksum. File access, inflation, digest computation, packet handling, stdout and the toolchain remain trusted. Blob availability and installation in a repository are outside this proof.

## Checks

The [build](build.log) passed. Bypassing validation of the tree [failed the proof](negative.log). The [first fixture](fixture-failure.log) assumed Git would create an empty index on empty input. The corrected [test](../../treeindexwrite/test.py) adds and removes a seed entry for that case. For nonempty trees it feeds recursive Git listings to `update-index -z --index-info`. These fresh reference indexes avoid cached tree extensions.

The [checked run](checked.log) matched both executables to their full verdicts. All 130 local inputs matched their hashes, including 122 checked against the queued parent. Seven complete indexes matched Git byte for byte, including raw names, shared subtrees and 128 files. For each generated index, Git reproduced the staged listing from `read-tree` and the original tree ID via `write-tree`.

The checker refused ten altered staged lists, ten coordinated snapshot changes and five trees with empty directories. The adapter emitted no index for a corrupt final subtree, 129 files or a third level. Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed [126 upstream tests](upstream.log).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck twolevel indexabletree indexpaths addfile indexsequence indexencode indexrecords indexheader indexentry indexwrite treeindex treeindexwrite |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/treeindexwrite/check.sh negative
docker exec "$box" bash /rt/rattle/treeindexwrite/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck|twolevel|indexabletree|indexpaths|addfile|indexsequence|indexencode|indexrecords|indexheader|indexentry|indexwrite|treeindex|treeindexwrite)/' evidence/treeindexwrite/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../treeindexwrite/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
