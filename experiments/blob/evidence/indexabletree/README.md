# M112 · Empty child trees disappear from file listings

[Watch the 24-second recap](demo.mp4) · [Specification](../../indexabletree/specs/Lib.antt) · [Checker](../../indexabletree/src/lib.rt)

A Git tree can record an empty directory. A recursive file listing has no entry for it. The [fixture](../../indexabletree/test.py) creates five such trees. Each has the same recursive file listing as a different tree without the empty directories. For each case Git populated a fresh index from only the listing via `update-index -z --index-info`. Running `write-tree` reproduced the tree without those directories.

## Proof and trust

With the declared buffer capacities, the total checker accepts exactly when [M86](../twolevel/README.md) validates the supplied snapshot and every immediate child has a nonempty listing. M86 enforces complete directory coverage and regular files inside each child. An empty root remains valid. This rule narrows the supported export profile. Git itself permits the five trees.

The proof covers the supplied two-level data and up to 128 files. The fresh-index comparisons are executable tests. The theorem does not establish general Git index compatibility, validate blob targets or prove Git's write-tree behavior. Host reads, inflation, frame digests, packet handling and the toolchain remain trusted.

## Results

The [initial build](termination.log) required a termination measure. The [measure](../../indexabletree/proofs/Invariants.antt) counts remaining children. The [optimized build](build.log) passed, and skipping the nonempty check [failed the proof](negative.log).

The [checked run](checked.log) matched both executables to their verdicts byte for byte. All 83 local input hashes matched, including 74 checked against the queued parent. M86 accepted all five file snapshots and M112 refused all five. Seven supported trees round-tripped, including an empty root, shared subtrees and 128 paths. Nine altered lists, a third level, 129 paths and a damaged final subtree failed without output. Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed [90 upstream tests](upstream.log).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck twolevel indexabletree |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/indexabletree/check.sh negative
docker exec "$box" bash /rt/rattle/indexabletree/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck|twolevel|indexabletree)/' evidence/indexabletree/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../indexabletree/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
