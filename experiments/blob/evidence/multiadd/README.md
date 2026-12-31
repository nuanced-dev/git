# M174 · Stage multiple tracked edits in one update

In a disposable repository with a canonical [M156](../bigindex/README.md) index and the checked tools, stage edits to the tree writer, literal add helper and decoder together.

```bash
python3 /path/to/multiadd/cli.py --literal-pathspecs add -- \
  blob/trees/main.rs blob/addfile/src/lib.rt blob/trees/src/lib.rt
```

## Proof and trust

The [specification](../../multiadd/specs/Lib.antt) consumes requested replacements in index order. Each supplied batch has at most 128 old entries. The [kernel](../../multiadd/src/lib.rt) proves the decision in both directions. Acceptance preserves the path sequence, requires the requested 20-byte IDs at matching paths and preserves all intervening IDs. No edits or proposed entries may remain at the end. The [measure](../../multiadd/proofs/Invariants.antt) decreases with the old row count. Bypassing the check on untouched IDs [failed verification](negative.log).

The [adapter](../../multiadd/cli.py) accepts 1–128 distinct tracked literal paths, uses [M160](../bigadd/README.md) to read regular non-executable files and requires an exact re-encoding of the old synthetic index. It checks each batch and the combined edit list before installing blobs. It rechecks the index, lock and working files before replacing the index once. Only the per-batch decision is proved here. The host is trusted for selection and complete coverage, framing, hashing, compression, object installation, file observations, lock ownership and atomic rename. The specifications and toolchain remain trusted. [M140 regressions](../../fixedroles/test.py) are unchanged.

Assume a stable private repository with loose SHA-1 objects, a stat-zero extensionless version 2 index up to 1 MiB and files up to 99,999 bytes. Later failures can leave unreachable objects. A directory sync failure after rename can report failure even though the index changed. Concurrent writers outside the lock protocol, filters, globbing, additions and deletions are outside this command.

## Comparison

The [test](../../multiadd/test.py) runs Git Verified without Git on PATH and uses pinned Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 with an alternate index in the same disposable object store. It reads staged blobs before Git adds them. Git compares tree IDs on index copies because writing a tree can add a cache extension. See the [run](checked.log), [upstream tests](upstream.log) and [edited 24-second recap](demo.mp4).

The three files fell in batches 18, 1 and 18 of a 2,349-entry index. The staged blobs, 191,853-byte listing, 71-byte cached diff and tree `1218e297380757bae802cd6be39958a37cc5886b` matched Git. Restaging the original working bytes in reverse argument order recovered the initial index exactly and produced an empty cached diff.

With the final file absent, the index stayed intact and none of the three proposed objects existed. A held lock was preserved. Symlinks, duplicate paths, an untracked input and six invalid batches were refused. All ten executables matched their verdicts. The upstream suites recorded 69 passes and six skips.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/multiadd/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/multiadd/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t3700-*sh t3703-*sh t3704-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
