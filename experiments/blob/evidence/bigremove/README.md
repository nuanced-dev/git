# M162 · Remove a staged path and keep the working file

From a disposable repository root with a synthetic [M156 index](../bigindex/README.md), run the following after staging the new source with [M161](../biginsert/README.md).

```bash
python3 /path/to/bigremove/cli.py update-index --force-remove -- blob/bigadd/src/lib.rt
```

The [test](../../bigremove/test.py) starts from the public experiments snapshot, stages M160’s source and then changes the working copy again. Removing the new entry clears the addition. Removing the tracked tree decoder stages a deletion. Both working edits survive. The [24-second recap](demo.mp4) presents the [recorded comparisons](checked.log) at edited timing.

## What is checked

The [kernel](../../bigremove/src/lib.rt) uses the [insertion relation in reverse](../../bigremove/specs/Lib.antt). For each original batch of at most 128 rows, a count of zero requires no change. A count of one requires removal of exactly the selected path with its supplied 20-byte ID. Retained paths and IDs must match in order. The [first proof](first.log) exposed a possible length overflow before comparison. The executable now bounds the retained length before adding the count. The [negative control](negative.log) rejects ignoring the exact count.

The [adapter](../../bigremove/cli.py) requires the path to be staged. It checks the original bytes by re-encoding, submits every batch, requires one removal in total, and installs the complete index under an exclusive lock. It never opens the target working file. We trust batch coverage, packet handling, SHA-1, stable private filesystem observations, cooperative locking, specifications and toolchain. The operation does not protect against a hostile concurrent writer or guarantee crash recovery.

The profile accepts literal paths in synthetic SHA-1 version 2 indexes up to 1 MiB with ordinary stage-zero entries, zero stat data and no extensions. An absent target is refused even if Git would treat it as a no-op. Preserving general index metadata and writing the full tree without Git remain open. [Earlier role regressions](../../fixedroles/test.py) remain separate.

## Results

Unstaging the addition took the index from 2,350 paths to 2,349 and recovered the initial bytes exactly. Removing the tracked decoder left 2,348 paths, a single deletion in the cached diff and tree `b2882d0219c11633a329a33fc0b08582c466c800`. The adapter refused a competing lock, absent target, symlink index and nonzero stat data. All 25 [upstream Git tests](upstream.log) passed on dec13ab65fd1479d0d70a320aeac692fd289dcf2.

All four stages matched Git on the complete staged listing, cached diff and tree ID. Adding the original decoder back recovered the initial index byte for byte. Six incorrect batches were refused. All 12 executables matched their verdicts and 221 source hash checks covered 220 distinct files.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigremove |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/bigremove/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/bigremove/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2101-*sh t2102-*sh t2103-*sh t2107-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
