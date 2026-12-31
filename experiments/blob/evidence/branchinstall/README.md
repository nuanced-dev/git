# M119 · Check the attached branch before installing an index

[Watch the 24-second recap](demo.mp4) · [Specification](../../branchinstall/specs/Lib.antt) · [Decision](../../branchinstall/src/lib.rt)

The caller supplies a short branch name and an expected commit ID. The [host](../../branchinstall/files.py) observes HEAD and the loose branch file under an exclusive index lock. It checks both again immediately before linking the completed file at the index name.

## Proof and trust

With the declared capacities, the total function accepts exactly when [M105](../branchtip/README.md) confirms a symbolic HEAD naming the expected branch and a canonical loose ref naming the supplied ID, and [M118](../commitinstall/README.md) accepts the index for that same commit. Success returns the exact synthetic index bytes and length. Failure returns length zero.

The profile covers a private standalone SHA-1 repository with loose refs and objects, an empty root or up to 128 regular files across two levels and bodies up to 9,999 bytes. Detached HEAD and packed refs are outside this branch check. The host handles object collection, inflation, hashes, observations, packets and filesystem operations. These steps and the toolchain remain trusted.

The index lock does not lock refs. The second observation detects changes that persist until the reread. A change and reversal between observations or a change after the final read can go unnoticed. The host assumes stable refs and objects, cooperative lock ownership and hard link support. A crash after linking can leave a lock.

## Results

The [build](build.log) passed. Skipping the branch check [failed the proof](negative.log). The [checked run](checked.log) matched all four executable copies to their verdicts. All 196 local input hashes matched, including 188 checked against the queued parent. Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed [153 upstream tests](upstream.log).

The [fixture](../../branchinstall/test.py) matched nine complete indexes against Git's synthetic bytes, staged listings after `read-tree HEAD` and tree IDs after `write-tree`. Cases included an empty root, raw names, 128 files and a root, child and merge sharing one tree.

The checker rejected a different branch at the same commit, detached HEAD and a stale tip with the same tree. The host refused an unborn branch. Switching HEAD or moving the branch after encoding left no index or lock. Identical retries preserved the original index. Tests also exercised contention, symlinks, interrupted writes, competing publication and corrupted objects.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck twolevel indexabletree indexpaths addfile indexsequence indexencode indexrecords indexheader indexentry indexwrite treeindex treeindexwrite indexinstall indexfile treeinstall blobguard manifestguard sourceinstall commits commitlink readhead commitinstall branchtip headref directref branchinstall |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/branchinstall/check.sh negative
docker exec "$box" bash /rt/rattle/branchinstall/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck|twolevel|indexabletree|indexpaths|addfile|indexsequence|indexencode|indexrecords|indexheader|indexentry|indexwrite|treeindex|treeindexwrite|indexinstall|indexfile|treeinstall|blobguard|manifestguard|sourceinstall|commits|commitlink|readhead|commitinstall|branchtip|headref|directref|branchinstall)/' evidence/branchinstall/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../branchinstall/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
