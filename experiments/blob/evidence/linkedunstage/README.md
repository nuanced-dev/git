# M269 · Unstage a new linked file and keep the later working draft

[Walkthrough](demo.mp4) · [Capture identity](identity.txt) · [Test](../../linkedunstage/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedunstage/cli.py) handles `git --literal-pathspecs restore --staged -- blob/trees/src/new.rt` for an addition absent from HEAD. M268 stages a binary file before a separate working edit. Git prepares disposable linked worktrees at two public experiments snapshots. The candidate runs with Git off PATH. The test uses a separate index for Git’s add and restore commands. The walkthrough displays excerpts from the logs.

## Proof boundary

The [kernel](../../linkedunstage/src/lib.rt) binds the literal path to the supplied tree request, checks that every supplied HEAD entry has a different name and decodes the staged object ID. The [contract](../../linkedunstage/specs/Lib.antt) requires each index window of up to 128 entries to preserve its rows or remove exactly the target with that ID, retaining all other rows in order. Omitting the absence check failed the [return proof](negative.log).

The host resolves HEAD, supplies complete tree and index windows, requires one removal overall, checks cached records and the rebuilt index, and rechecks the root and index before lock replacement. It also handles hashes, compression and filesystem calls. The executable wrapper parses packets. The profile assumes stable private siblings, loose SHA-1 objects, regular non-executable files, a stage-zero v2 index, and no filters or concurrent writers. The test checks draft preservation separately from the window proof.

## Results

The staged addition brought the listing to 2,350 records. After a second edit, status showed AM. Restoring the index matched both the original 2,349 records and Git’s alternate index at `dec13ab65fd1479d0d70a320aeac692fd289dcf2`. Tracked status for the directory was empty. Git listed the draft as untracked and its bytes, including the NUL, were unchanged. The sibling index and primary HEAD stayed unchanged. A held lock, a path present in HEAD and a repeat restore were refused.

All 23 executables matched their verdicts. The run recorded 476 SHA-256 hashes, including 396 inputs checked against the previous public tree. Five upstream Git scripts passed 190 tests and skipped 10.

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
COPYFILE_DISABLE=1 tar cf - loosepath addfile ancestor ancestorpath bigadd bigcached bigindex biginsert bigremove bigreplace bigstage bigstatus bigwork branchtip chaincheck commitlink commits currentbranch diffcheck directref dirfiles dirrestore dirstatus frames headref indexencode indexentry indexheader indexpaths indexrecords indexsequence largeadd largeblob largewrite linkedadd linkedaddedstatus linkedbranch linkeddeletedstatus linkeddirstatus linkedfiles linkedhead linkedinsert linkedunstage linkedmultistatus linkedpath linkedshow linkedstage linkedstatus linkedtree listtree looseread loosewrite mixedadd mixedrestore multiadd multirestore oidcodec pastrestore pathstatus readhead rebuild recursivediff recursivetree restoreall restoredeleted revisiondiff rootrestore showfile stagediff statadd statfile statrestore trackedupdate treediff treepath trees unframe |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedunstage/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedunstage/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t2070-restore.sh t2072-restore-pathspec-file.sh t1506-rev-parse-diagnosis.sh t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
