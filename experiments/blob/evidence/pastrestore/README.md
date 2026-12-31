# M182 · Restore a staged directory from an earlier commit

[Watch the walkthrough](demo.mp4) or inspect the [comparison with pinned Git](checked.log).

The [test](../../pastrestore/test.py) imports two adjacent public experiments trees into disposable first-parent history. The newer snapshot adds eight files in the recursive tree reader package and changes the site builder. It starts with the newer index and a separate local edit to the site builder.

```bash
git --literal-pathspecs restore --staged --source=HEAD~1 -- blob/recursivetree
git --literal-pathspecs restore --staged --source=HEAD~0 -- blob/recursivetree
git --literal-pathspecs restore --staged --source=HEAD~1 -- site
git --literal-pathspecs restore --staged --source=HEAD~0 -- site
```

## Proof and trust

The [specification](../../pastrestore/specs/Lib.antt) and [implementation](../../pastrestore/src/lib.rt) require the requested depth to match the supplied chain depth. M149 checks the attached branch, chain and selected commit. The proposed traversal root must equal that commit’s tree ID. The [negative control](negative.log) omits this equality and fails verification.

The [adapter](../../pastrestore/cli.py) passes the checked root to recursive traversal. M181 compares selected rows from this source with the proposed index in each batch. The host remains responsible for argument parsing, connecting these steps, enumerating complete trees, supplying observations and batching all paths. It rechecks HEAD, the index and lock before replacement. The proof trusts the toolchain and excludes SHA-1, compression, filesystem operations, races and crash recovery.

This covers one literal directory, canonical decimal first-parent depths 0–31 within available history, regular non-executable files, attached HEAD, loose SHA-1 objects and an extensionless zero-stat version 2 index up to 1 MiB in a stable private repository. Arbitrary revision expressions, packed storage and ordinary Git index metadata remain outside this operation.

## Observations

All four restores matched Git on staged listings, cached name-status diffs and tree IDs. Restoring the package from the parent staged eight deletions and left all eight working files intact. Restoring the site from the parent staged its older `build.mjs` while preserving the local edit. Each return to `HEAD~0` recovered the original 2,349-entry index byte for byte and tree `d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983`.

The checker refused a mismatched depth and a substituted tree ID. A held lock, a request beyond the root and a noncanonical depth left the index unchanged. All nine executables matched their verdicts. The separate [upstream Git tests](upstream.log) passed 57 cases.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/pastrestore/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/pastrestore/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2070-*sh t2072-*sh t1506-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
