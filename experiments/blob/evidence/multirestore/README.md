# M175 · Unstage selected edits while keeping working files

In a stable disposable repository with an attached HEAD, a canonical [M156](../bigindex/README.md) index and checked tools, unstage the writer and add helper together. Other staged changes stay in the index.

```bash
python3 /path/to/multirestore/cli.py --literal-pathspecs restore --staged -- \
  blob/trees/main.rs blob/addfile/src/lib.rt
```

## Proof and trust

The [specification](../../multirestore/specs/Lib.antt) pairs requested index rows with the supplied HEAD rows in order. The [kernel](../../multirestore/src/lib.rt) proves acceptance exactly when the names match and two [M174](../multiadd/README.md) checks succeed. Applying the requested old IDs must leave the old batch unchanged. Applying the supplied HEAD IDs must yield the proposed batch. Together these checks require matching old IDs and preserve all unrelated entries. Recursion decreases the [remaining request count](../../multirestore/proofs/Invariants.antt). Ignoring the name comparison [failed verification](negative.log).

The [adapter](../../multirestore/cli.py) accepts 1–128 distinct literal paths present in both HEAD and the index. It uses the [recursive listing](../recursivetree/README.md), assigns requests to batches of up to 128 rows and checks coverage. It rechecks the attached branch, index and lock before one rename. Working files are never opened by the restore command.

The proof takes the batches and HEAD observations as inputs. The host is trusted for argument parsing, traversal, complete coverage, framing, object lookup, SHA-1, compression, filesystem stability, lock ownership and rename. Specifications and tools are trusted. A directory sync failure can occur after replacement. The profile covers loose SHA-1 objects, regular files and a stat-zero extensionless version 2 index up to 1 MiB. It excludes unmerged stages, added or deleted paths, directory expansion and concurrent writers. [M140 regressions](../../fixedroles/test.py) remain separate.

## Comparison

The [test](../../multirestore/test.py) stages three edits across two batches of the 2,349-entry public experiments snapshot. It then changes the working writer again. Pinned Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 uses an alternate index. Git Verified runs without Git on PATH. The test compares staged blob bytes, full listings, cached name-status output and tree IDs on index copies. See the [run](checked.log), [upstream suites](upstream.log) and [edited 24-second recap](demo.mp4).

Both restores matched Git. The first left only the decoder staged, with a 24-byte cached diff and tree `a0d1154ef03fa693925d523853b7083decd7ecb1`. The second recovered the initial index byte for byte, an empty cached diff and tree `d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983`. Each listing contained 191,853 bytes. All working edits survived.

A held lock, missing final path and duplicate request left the index intact. Six malformed batches were refused, including stale IDs and crossed paths. All eleven executables matched their verdicts. The three upstream suites passed all 57 tests.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd multirestore |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/multirestore/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/multirestore/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2070-*sh t2072-*sh t1506-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
