# M268 · Stage a new file in a linked worktree and verify its stored bytes

[Walkthrough](demo.mp4) · [Capture identity](identity.txt) · [Test](../../linkedinsert/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedinsert/cli.py) runs the equivalent of `git --literal-pathspecs add -- blob/trees/src/new.rt` in a disposable linked worktree. Git prepares two public experiments snapshots. The candidate runs with Git off PATH and writes the blob before the oracle stages the same bytes in a separate index. The walkthrough displays excerpts of this comparison.

## Proof boundary

The [kernel](../../linkedinsert/src/lib.rt) checks the [contract](../../linkedinsert/specs/Lib.antt) with 100,010 bytes of scratch space. The working body must equal the stored readback. In each output window of at most 128 entries, every target row must carry the supplied 20-byte ID and skipping the target must recover the old window in order. Removing the readback comparison failed the [return proof](negative.log).

The host checks absence, inserts once, sorts and partitions the rows, audits the complete index, hashes and compresses objects, and rechecks the working file and lock before replacing the index. The proof is local to supplied windows. Global uniqueness and coverage depend on that host logic. The wrapper parses packets. The profile assumes stable private siblings, loose SHA-1 storage, stage-zero v2 entries, no ignores, filters or concurrent writers, and a new non-executable regular file up to 99,999 bytes. A failed operation can leave an unreferenced object. Comparisons use stage records because cached stat fields can differ.

The [first build](capacity.log) left a capacity obligation at the call from main. The executable now checks the scratch length before entering the proved function. This preserves the original contract.

## Results

All 2,350 stage records matched Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2`. The 12-byte staged blob retained its embedded NUL through a later edit and deletion. Directory status matched Git byte for byte for A, AM and AD. The sibling index and primary HEAD stayed unchanged. Missing files, symlinks, held locks, occupied paths and substitutions of the path, ID or stored body were refused.

All 22 executables matched their verdicts. The comparison log records 461 SHA-256 hashes, including 385 inputs checked against the prior public tree. Five upstream Git scripts passed 202 tests and skipped 16.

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
COPYFILE_DISABLE=1 tar cf - loosepath addfile ancestor ancestorpath bigadd bigcached bigindex biginsert bigreplace bigstage bigstatus bigwork branchtip chaincheck commitlink commits currentbranch diffcheck directref dirfiles dirrestore dirstatus frames headref indexencode indexentry indexheader indexpaths indexrecords indexsequence largeadd largeblob largewrite linkedadd linkedaddedstatus linkedbranch linkeddeletedstatus linkeddirstatus linkedfiles linkedhead linkedinsert linkedmultistatus linkedpath linkedshow linkedstage linkedstatus linkedtree listtree looseread loosewrite mixedadd mixedrestore multiadd multirestore oidcodec pastrestore pathstatus readhead rebuild recursivediff recursivetree restoreall restoredeleted revisiondiff rootrestore showfile stagediff statadd statfile statrestore trackedupdate treediff treepath trees unframe |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedinsert/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedinsert/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t3700-add.sh t3703-add-magic-pathspec.sh t3704-add-pathspec-file.sh t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
