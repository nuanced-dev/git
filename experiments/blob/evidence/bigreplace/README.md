# M159 · Replace one staged object in the full experiments index

From a disposable repository root with an [M156 index](../bigindex/README.md) and the checked adapters, supply a nonzero lowercase SHA-1 blob ID.

```bash
python3 /path/to/bigreplace/cli.py update-index --cacheinfo "100644,$ID,blob/trees/src/lib.rt"
```

The [test](../../bigreplace/test.py) starts with 2,349 entries from the public experiments snapshot. Pinned Git stores an edited copy of the 11,268-byte tree decoder. Git Verified stages that ID and then restores the original ID. A separate working edit stays in place. The [24-second recap](demo.mp4) presents the [recorded run](checked.log) at edited timing.

## Proof and trust

For any supplied target and 20-byte replacement, the [kernel](../../bigreplace/src/lib.rt) checks the [replacement rule](../../bigreplace/specs/Lib.antt) over batches of at most 128 entries. Every path stays in position. Every matching entry gets the supplied ID. Every other entry retains its ID. An [ambiguous numeral](type.log) in the missing-row case was corrected with explicit Boolean constants. The [negative control](negative.log) failed its proof obligation when the comparison for unrelated IDs was removed.

The [adapter](../../bigreplace/cli.py) reads M157 staged rows and requires a unique tracked path. It re-encodes the original index with M156 and requires byte equality before making a change. This limits the operation to synthetic SHA-1 version 2 indexes up to 1 MiB with zero stat data, regular stage-zero entries and no extensions. It locks exclusively, checks the original and proposed bytes again, then renames the lock over the index.

We trust the supplied ID and its object availability, specifications, toolchain, packet decoding, complete batch coverage, SHA-1, stable private directory and cooperative locking. The proof does not cover concurrent filesystem changes or crash recovery. The operation cannot yet stage directly from the working file in this large index. [Earlier role regressions](../../fixedroles/test.py) remain separate.

## Results

Both replacements matched Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 on exact index bytes, all 191,853 bytes of staged listing, cached name-status output and tree ID. The edit produced a single modification and tree `fca82baf81740f6941ec4d14f00fb0391ae33857`. Restoring the original ID recovered the initial index byte for byte and tree `d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983`. HEAD and the working file were unchanged.

The adapter refused a competing lock, missing path, null ID, symlink, nonzero stat data and an extension. The kernel refused a missed replacement, an unrelated edit, an omission and a rename. Eight executables matched their verdicts, 185 source hashes matched the workspace and all 25 [upstream tests](upstream.log) passed.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/bigreplace/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/bigreplace/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2101-*sh t2102-*sh t2103-*sh t2107-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
