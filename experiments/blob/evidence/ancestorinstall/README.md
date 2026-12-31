# M123 · Recover an index from a first-parent ancestor

Given a full tip ID and a depth from 0 through 31, the [adapter](../../ancestorinstall/files.py) gathers a tentative chain and an index proposal. A merge can have two valid parent snapshots. Only the first parent qualifies for a one-step request.

## Proof and trust

With the stated buffer capacities, the [total encoder](../../ancestorinstall/src/lib.rt) succeeds exactly under the [specified conditions](../../ancestorinstall/specs/Lib.antt). [M90](../chaincheck/README.md) checks every supplied commit body against its loose frame and checks the first-parent links. The selected ID line must equal the canonical line for the commit passed to [M118](../commitinstall/README.md). Success yields the exact synthetic version 2 index bytes and length with the supplied checksum. Failure returns length zero.

The caller supplies the starting ID. Resolving HEAD, reading and inflating objects, hashing, packet handling and filesystem operations remain trusted along with the specifications and toolchain. Use a stable, disposable repository with loose SHA-1 objects, supported commit bodies, at most two path components and 128 regular files. Empty subtrees are excluded. The host writes the complete proposal to an exclusive lock and links it into an absent index. The proof does not establish crash durability.

## Evidence

The [first build](first.log) lacked the equality helper. The [second](second.log) needed its explicit byte-equality lemma. The corrected [build](build.log) passed and bypassing the ID comparison [failed the proof](negative.log). Six [upstream Git suites](upstream.log) passed all 126 tests on `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

The [checked run](checked.log) matched all four executable copies to their verdicts. All 197 local input hashes matched, including 189 checked against the queued parent. Nine synthetic indexes matched Git's independently populated index bytes. For a merge, the staged listings and rebuilt tree IDs agreed with Git at depths 0, 1 and 2.

The [fixture](../../ancestorinstall/test.py) supplied the second parent's valid snapshot and checksum for depth 1. The checker refused that packet, a changed intermediate body, truncation and a mismatched depth. Existing index, lock contention, symlinks, interrupted writes, competing creation and damaged loose objects were also exercised. The [24-second demo](demo.mp4) recaps the results.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck twolevel indexabletree indexpaths addfile indexsequence indexencode indexrecords indexheader indexentry indexwrite treeindex treeindexwrite indexinstall indexfile treeinstall blobguard manifestguard sourceinstall commits commitlink readhead commitinstall directref ancestor chaincheck ancestorinstall |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/ancestorinstall/check.sh negative
docker exec "$box" bash /rt/rattle/ancestorinstall/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck|twolevel|indexabletree|indexpaths|addfile|indexsequence|indexencode|indexrecords|indexheader|indexentry|indexwrite|treeindex|treeindexwrite|indexinstall|indexfile|treeinstall|blobguard|manifestguard|sourceinstall|commits|commitlink|readhead|commitinstall|directref|ancestor|chaincheck|ancestorinstall)/' evidence/ancestorinstall/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../ancestorinstall/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
