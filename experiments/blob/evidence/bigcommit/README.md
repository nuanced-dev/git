# M165 · Create a child commit from the full index

Run `python3 /path/to/bigcommit/cli.py main PARENT -m MESSAGE` from the root of a stable private SHA-1 repository with the checked tools. Supply the expected attached tip as a full lowercase ID. The command writes the staged tree and a single-parent commit, prints the new ID and leaves the branch in place. The test identity and timestamp are fixed. Branch names follow the [loose branch profile](../../branchtip/tip.py). Messages must be UTF-8 and the completed commit body must fit in 9,999 bytes.

The [test](../../bigcommit/test.py) places the public experiments tree under a disposable root commit. It creates the original 2,349-entry index with [read-tree](../bigindex/README.md) and stages the M160 implementation with [literal add](../biginsert/README.md). The candidate runs without Git on PATH. In a separate copy, Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 writes the tree and runs commit-tree with the same parent, identity and message. See the [run log](checked.log) and [edited 24-second recap](demo.mp4).

## Proof and trust

The [contract](../../bigcommit/specs/Lib.antt) requires an attached HEAD naming the requested branch and a canonical loose ref naming the supplied parent. The [kernel](../../bigcommit/src/lib.rt) passes that same parent to the [staged commit serializer](../../stagedcommit/specs/Lib.antt). Given the stated length bounds and 9,999 bytes of output space, acceptance is equivalent to the branch check and the staged serializer's tree-line and size conditions. On success the returned bytes are the specified child body for the supplied identity and completed message. [Removing the branch check](negative.log) failed verification.

The [adapter](../../bigcommit/cli.py) checks the parent object, calls [ordinary write-tree](../presenttree/README.md), reads back the root tree, rechecks branch observations and installs the commit. The proof depends on supplied observations. We trust host orchestration, packet framing, repository stability, filesystem reads and writes, SHA-1, compression, the specifications and the toolchain. The recheck cannot exclude concurrent changes. Loose object availability alone does not establish blob integrity. Failed operations can leave unreachable objects. Moving a branch from this full index remains open. [M140 regressions](../../fixedroles/test.py) remain separate.

## Results

All 17 tested binaries matched their verdicts. The candidate rejected a different branch with the same tip, a stale parent, detached HEAD and a malformed tree line. The [upstream Git tests](upstream.log) had 71 passes and six skips.

The [initial run](first.log) records the full build and a test harness failure. Pinned Git rejected the combined `diff-tree -rz` argument with exit 129. The corrected comparison passes `-r` and `-z` separately and reuses the verified executables.

Git and the candidate produced identical 217-byte commit bodies and the same child ID. The only change reported by diff-tree was the addition of `blob/bigadd/src/lib.rt`. Strict fsck passed. HEAD, refs, index bytes and the working source stayed unchanged. All 254 source hash checks passed, and the recorded binary, verdict and theorem hashes were identical across runs.

| Disposable repository | Object ID |
| --- | --- |
| Parent | `295f727d1d0158dc8eb48962bb90befc77e4084d` |
| Tree with 2,350 paths | `d03f27217530b3b5cc6cc5c51ce13a7cf3ed8b0d` |
| Child | `0a8b6edab771f43443e63127d07b98ea0036173a` |
## Replay

Use a disposable container prepared with [setup.sh](../../setup.sh) and [reference.sh](../../reference.sh). Run from the repository root with BOX set to the container name. The pack includes the two selected subtrees and their descendants only. On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
old=$(git rev-parse 85681139c748fa499b67e1d0273e31069a5d17de:experiments)
new=$(git rev-parse 2154dd44cabd8ca9b85c73841a7daae99fd03c9a:experiments)
test "$old" = a63b22ed16404665f01c5fb49c7b5c1249312f4c
test "$new" = d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983
pack=$(mktemp)
printf '%s\n' "$old" "$new" | git pack-objects --stdout --revs >"$pack"
cd experiments/blob
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$BOX" tar xf -
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread trees listtree oidcodec treepath largeblob loosewrite largewrite \
  showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite \
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/bigcommit/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/bigcommit/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t1100-*sh t3100-*sh t3700-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
