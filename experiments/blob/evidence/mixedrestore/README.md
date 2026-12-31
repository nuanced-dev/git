# M177 · Unstage new files alongside tracked edits

In a stable disposable repository with the checked tools, attached HEAD and a canonical [M156](../bigindex/README.md) index, unstage the writer edit and the new staging source together.

```bash
python3 /path/to/mixedrestore/cli.py --literal-pathspecs restore --staged -- \
  blob/trees/main.rs blob/multiadd/src/lib.rt
```

The writer's index entry returns to its HEAD version. The new source becomes untracked. Both working files keep their latest contents.

## Proof and trust

The [specification](../../mixedrestore/specs/Lib.antt) and [kernel](../../mixedrestore/src/lib.rt) connect two checks through the same intermediate batch. Inserting the dropped rows using [M176](../mixedadd/README.md) must reproduce the original index batch exactly. Restoring selected surviving paths from supplied HEAD rows using [M175](../multirestore/README.md) must then yield the proposed batch. The proof establishes both directions for supplied lists. Ignoring the original index [failed verification](negative.log).

The [adapter](../../mixedrestore/cli.py) accepts 1–128 distinct literal files present in the index. It reads the [recursive HEAD listing](../recursivetree/README.md), classifies selected paths missing from it as removals and groups old rows into batches of at most 128. It checks coverage, HEAD, the index and lock before one rename. The host is trusted for classification, complete traversal and batching, framing, SHA-1, compression, filesystem observations and locking. Specifications and the toolchain remain trusted. [M140 regressions](../../fixedroles/test.py) are unchanged.

The profile covers regular files in a private loose SHA-1 repository with a stat-zero extensionless version 2 index up to 1 MiB. It excludes staged deletions, directory expansion, file-directory transitions, unmerged stages and concurrent writers. A directory sync failure can be reported after replacement.

## Comparison

The [test](../../mixedrestore/test.py) stages three edits and two actual M174 sources in the public experiments snapshot. Both files selected for the first restore receive a further local edit. The candidate runs without Git on PATH. Pinned Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 uses an alternate index. Tree IDs come from Git on disposable index copies. See the [run](checked.log), [upstream tests](upstream.log) and [edited 24-second recap](demo.mp4).

Both restores matched Git. The first left 2,350 index entries, one staged addition and two staged edits. Its cached diff measured 81 bytes and its tree was `57ce5510d01dfa2a34452389bda6300f5b205bcb`. Unstaging the remaining three files recovered the original 2,349-entry index byte for byte and an empty cached diff. All five working files retained their latest bytes.

The adapter refused a held lock, a missing last path and a duplicate without changing the index. The kernel rejected seven malformed batches, including a wrong removal ID and a mismatched HEAD path. All eleven executables matched their verdicts. The upstream suites passed all 57 tests.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/mixedrestore/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/mixedrestore/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2070-*sh t2072-*sh t1506-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
