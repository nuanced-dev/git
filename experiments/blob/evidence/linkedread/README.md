# M216 · Create a missing linked index from history

[Walkthrough](demo.mp4) · [Build and tests](checked.log) · [Test source](../../linkedread/test.py) · [Upstream tests](upstream.log)

The [adapter](../../linkedread/cli.py) handles `read-tree HEAD~N` only when the linked checkout lacks an index. It checks the private administrative paths with M206, resolves the revision with M213, traverses the shared tree with M215 and encodes stage-zero records with M156. The [kernel](../../linkedread/src/lib.rt) checks the historical root line against the traversal ID. Its [contract](../../linkedread/specs/Lib.antt) also requires M183’s exact correspondence of every supplied path and raw object ID with a parsed record. M157 independently decodes the full proposed index.

The host rechecks the linked directory, revision, lock identity and bytes, then creates the index with a hard link. It refuses an existing destination. The proof covers individual batches. Stable private paths, traversal and batch coverage, process wiring, filesystem operations, SHA-1 and zlib remain trusted. The profile uses loose SHA-1 objects, simple attached branches or detached HEAD, bounded single-parent commits, regular 100644 files and a v2 index up to 1 MiB. Existing-index replacement, merges and packed storage remain outside this operation.

## Regression

The [first run](first.log) passed all verdict comparisons but refused the first valid installation. The host reused the depth variable for the byte count returned by the write. The final revision check then received an out-of-range depth. A separate requested-depth variable preserves the revision through the write. The retry reused the same checked binaries.

## Results

The attached tip produced 2,349 entries and 191,853 listing bytes. The detached checkout loaded its parent with 2,336 entries and 190,768 listing bytes. Both listings matched Git’s alternate indexes byte for byte. Git reconstructed both original tree IDs from copies of the installed indexes. The primary and sibling indexes remained intact.

All 12 executables matched their verdicts, the successful run records 377 SHA-256 hashes and all 25 upstream tests passed. The adapter refused a held lock, excessive depth and existing destinations. The kernel refused a malformed root line, substituted traversal or source ID and a changed record tail. Omitting the record check left the theorem open in the [negative control](negative.log).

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedread/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedread/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t1009-*sh t1012-*sh t1003-*sh t1008-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
