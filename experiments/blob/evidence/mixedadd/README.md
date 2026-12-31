# M176 · Stage new files alongside tracked edits

In a stable disposable repository with the checked tools and a canonical [M156](../bigindex/README.md) index, stage the new implementation and specification of [M174](../multiadd/README.md) together with three existing source edits.

```bash
python3 /path/to/mixedadd/cli.py --literal-pathspecs add -- \
  blob/trees/main.rs blob/multiadd/src/lib.rt blob/addfile/src/lib.rt \
  blob/trees/src/lib.rt blob/multiadd/specs/Lib.antt
```

## Proof and trust

The [specification](../../mixedadd/specs/Lib.antt) uses M174 to relate old rows to an intermediate list containing only tracked replacements. Removing the supplied insertions in order from the final list must recover that intermediate list exactly. The [kernel](../../mixedadd/src/lib.rt) proves this decision in both directions, including equality with each supplied inserted ID and exhaustion of both input lists. Its [termination measure](../../mixedadd/proofs/Invariants.antt) counts remaining proposed rows. Ignoring the inserted ID [failed verification](negative.log).

The [adapter](../../mixedadd/cli.py) checks the old encoding, sorts the union and uses M156 for index encoding, uniqueness and file-directory checks. For every window of up to 128 proposed rows it supplies corresponding old rows, replacements, insertions and intermediate rows. It checks total coverage before writing objects. The host remains trusted for path classification, partitioning, complete coverage, framing, SHA-1, compression, file observations, locking and one index rename. The specifications and toolchain are trusted. [M140 regressions](../../fixedroles/test.py) remain separate.

The profile accepts 1–128 distinct explicit regular non-executable files up to 99,999 bytes each in a private loose SHA-1 repository with a stat-zero extensionless version 2 index up to 1 MiB. Use paths free of ignore rules and filters. Directory expansion, deletions and concurrent writers are excluded. A late failure may leave unreachable blobs or report a directory sync error after rename.

## Comparison

The [test](../../mixedadd/test.py) starts with 2,349 public experiments paths. It reads back each staged blob before Git can install it, then compares against pinned Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 using an alternate index. Git Verified runs without Git on PATH. Tree IDs come from Git on disposable index copies. See the [run](checked.log), [upstream tests](upstream.log) and [edited 24-second recap](demo.mp4).

All five staged blobs matched. The 2,351-entry listing (192,007 bytes), cached diff (129 bytes) and tree `8ae1dc570d623c83d1d6ca5ddc46b02ebdaac280` agreed with Git. Repeating the add in reverse argument order preserved the index byte for byte and left working files intact.

A missing last path left the index unchanged and none of the five proposed blobs present. The adapter refused a file-directory conflict, symlink, held lock and duplicate path. Kernel tests covered insertions at both ends and in the middle, an empty base and seven malformed batches. All ten executables matched their verdicts. The upstream suites recorded 69 passes and six skips.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/mixedadd/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/mixedadd/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t3700-*sh t3703-*sh t3704-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
