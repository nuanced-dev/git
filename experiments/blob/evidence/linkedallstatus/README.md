# M271 · Report tracked changes and untracked files in one linked directory

[Reviewed walkthrough](demo.mp4) · [Capture identity](identity.txt) · [Comparison](checked.log) · [Upstream tests](upstream.log) · [Test](../../linkedallstatus/test.py)

The [adapter](../../linkedallstatus/cli.py) implements `git --literal-pathspecs status --porcelain=v1 -z --untracked-files=all --no-renames -- blob/trees/` for a bounded directory. Git prepares two disposable linked worktrees using public experiments snapshots. Candidate commands run with Git off PATH. The walkthrough displays comparison log excerpts.

## Proof boundary

The [kernel](../../linkedallstatus/src/lib.rt) uses M270 to check directory membership and absence from all supplied stage names. With four bytes beyond the path length, the [contract](../../linkedallstatus/specs/Lib.antt) guarantees two question marks, a space, the original path and NUL for a selected path. Rejection leaves the buffer unchanged. Replacing the second question mark with a space failed the [return proof](negative.log).

M267 supplies tracked changes. The host enumerates and sorts paths, supplies complete observations, checks the root and index listing again and appends the untracked records. Packet decoding, hashing, compression and filesystem access remain trusted. This assumes stable private siblings, a loose SHA-1 store, stage-zero v2 entries, regular non-executable files, no nested repositories, filters or applicable ignore rules. The directory must exist at HEAD. The profile limits the HEAD and index union to 128 names, the working scan to 256 entries and 128 files, paths to 4,094 bytes and tracked bodies to 99,999 bytes.

## Results

Five comparisons matched Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2`. The new path moved from untracked to staged, then showed a later edit. Unstaging preserved the draft. The final comparison reported one tracked edit followed by three untracked names. The symlink case was refused.

All 25 executables matched their verdicts, with 495 hashes recorded and 410 prior public inputs matched. The upstream scripts passed 200 tests and skipped 16.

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
COPYFILE_DISABLE=1 tar cf - loosepath addfile ancestor ancestorpath bigadd bigcached bigindex biginsert bigremove bigreplace bigstage bigstatus bigwork branchtip chaincheck commitlink commits currentbranch diffcheck directref dirfiles dirrestore dirstatus frames headref indexencode indexentry indexheader indexpaths indexrecords indexsequence largeadd largeblob largewrite linkedadd linkedaddedstatus linkedbranch linkeddeletedstatus linkeddirstatus linkedfiles linkedhead linkedinsert linkedunstage linkedothers linkedallstatus linkedmultistatus linkedpath linkedshow linkedstage linkedstatus linkedtree listtree looseread loosewrite mixedadd mixedrestore multiadd multirestore oidcodec pastrestore pathstatus readhead rebuild recursivediff recursivetree restoreall restoredeleted revisiondiff rootrestore showfile stagediff statadd statfile statrestore trackedupdate treediff treepath trees unframe |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedallstatus/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedallstatus/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t2070-restore.sh t3700-add.sh t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
