# M136 · Verify all six tools together

[Watch the 24-second recap](demo.mp4) or inspect the [test run](checked.log).

The [checker](../../toolset/src/lib.rt) accepts exactly when the candidate list has the six names below in this order, each executable contains 1 through 1,048,576 bytes, and the entire list equals the supplied verdict list. The [specification](../../toolset/specs/Lib.antt) fixes the order independently of both inputs.

1. checkoutall
2. branchinstall
3. treeindexwrite
4. checkoutfile
5. indexsnapshot
6. looseread

The [adapter](../../toolset/main.rs) reads two lists. Each starts with a one-byte count. Each entry has a two-byte name length and four-byte body length in big-endian order followed by the raw name and body. Total input is capped at 13,400,000 bytes.

## Evidence

- The [build](build.log) passed after fixing [list syntax](syntax.log) and adding a [termination measure](measure.log). Removing the roster check [failed the proof](negative.log).
- The [test](../../toolset/test.py) accepted the real roster and six maximum-size bodies. It rejected 78 challenges, including all six shared omissions, all 15 shared pair swaps, and a fresh build of the same reader under the original verdict.
- All six tools, the checker and the alternate reader matched their own verdict files byte for byte. The reader passed 28 comparisons against Git cat-file on 14 loose objects. The [upstream tests](upstream.log) recorded 163 passes and two skips with Git pinned at dec13ab65fd1479d0d70a320aeac692fd289dcf2.

## Trust boundary

Replacing both a candidate and its named verdict with the alternate reader passed. The host must retain trusted verdicts independently, associate them with the right roles and keep files stable through execution. The theorem covers the supplied typed lists. It assumes the proof and compilation toolchain and leaves packet parsing, file collection and execution to the host. It provides no authentication or guarantee about which file will later run.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - addfile blobguard branchinstall branchtip checkoutall checkoutfile commitinstall commitlink commits dircheck directref frames headref indexabletree indexencode indexentry indexfile indexheader indexinstall indexpaths indexrecords indexsequence indexsnapshot indexwrite loosepath looseread manifestguard oidcodec readhead rebuild rootcheck showfile sourceinstall subtreecheck toolset treedirs treeindex treeindexwrite treeinstall trees treesnapshot twolevel unframe |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/toolset/check.sh negative
docker exec "$box" bash /rt/rattle/toolset/check.sh
grep -E '^[0-9a-f]{64}  (addfile|blob|blobguard|branchinstall|branchtip|checkoutall|checkoutfile|commitinstall|commitlink|commits|dircheck|directref|frames|headref|indexabletree|indexencode|indexentry|indexfile|indexheader|indexinstall|indexpaths|indexrecords|indexsequence|indexsnapshot|indexwrite|loosepath|looseread|manifestguard|oidcodec|readhead|rebuild|rootcheck|showfile|sourceinstall|subtreecheck|toolset|treedirs|treeindex|treeindexwrite|treeinstall|trees|treesnapshot|twolevel|unframe)/' evidence/toolset/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../toolset/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
