# M118 · Install a fresh index from an explicit commit

[Watch the 24-second recap](demo.mp4) · [Specification](../../commitinstall/specs/Lib.antt) · [Decision](../../commitinstall/src/lib.rt)

The [host](../../commitinstall/files.py) reads a loose commit and uses its apparent tree ID to gather a proposal. The final packet omits that proposed ID. Only the tree ID returned by [M71](../readhead/README.md) can enter the [M117](../sourceinstall/README.md) installation check.

## Proof and trust

With the declared capacities, success is equivalent to a valid commit selection and acceptance of its tree by M117. Success returns the exact synthetic version 2 index bytes and length. Failure returns length zero. The comparison checks one commit snapshot without traversing its parents or resolving a branch.

This covers SHA-1 loose objects, the bounded commit profile, an empty root or up to 128 regular files across two levels, and bodies up to 9,999 bytes. The host supplies the requested ID, reads and inflates objects, computes digests, handles packets and performs filesystem operations. These steps and the toolchain remain trusted. Collection precedes locking and assumes stable objects in a private repository. The exclusive lock and hard link protect against overwriting an index. A crash after linking can leave a lock.

## Results

The [first build](arguments.log) caught two omitted arguments for the source and frame lists. The [corrected build](build.log) passed. Using the commit ID as the tree ID [failed the proof](negative.log).

The [checked run](checked.log) matched all four executable copies to their verdicts. All 178 local input hashes matched, including 170 checked against the queued parent. Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed [126 upstream tests](upstream.log).

The [fixture](../../commitinstall/test.py) compared nine complete indexes with Git's synthetic bytes, staged listings after `read-tree COMMIT`, and tree IDs after `write-tree`. Cases included an empty root, raw names, 128 files and a root, child and merge sharing one tree.

A valid tree accepted by M117 failed under a commit naming another tree, even with the correct checksum for the proposed index. The host substitution test left no index or lock. Four modified commit fields, invalid commit IDs, damaged objects, 129 files and deeper paths failed. Identical retries preserved the original index. Tests also exercised lock contention, symlinks, interrupted writes and a competing file at publication.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck twolevel indexabletree indexpaths addfile indexsequence indexencode indexrecords indexheader indexentry indexwrite treeindex treeindexwrite indexinstall indexfile treeinstall blobguard manifestguard sourceinstall commits commitlink readhead commitinstall |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/commitinstall/check.sh negative
docker exec "$box" bash /rt/rattle/commitinstall/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck|twolevel|indexabletree|indexpaths|addfile|indexsequence|indexencode|indexrecords|indexheader|indexentry|indexwrite|treeindex|treeindexwrite|indexinstall|indexfile|treeinstall|blobguard|manifestguard|sourceinstall|commits|commitlink|readhead|commitinstall)/' evidence/commitinstall/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../commitinstall/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
