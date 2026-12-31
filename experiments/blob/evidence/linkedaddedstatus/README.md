# M267 · Report newly staged files alongside edits and deletions

[Walkthrough](demo.mp4) · [Capture identity](identity.txt) · [Test](../../linkedaddedstatus/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedaddedstatus/cli.py) handles `git --literal-pathspecs status --porcelain=v1 -z --untracked-files=no --no-renames -- blob/trees/` in disposable linked worktrees prepared by Git from two public experiments snapshots. Candidate commands run with Git off PATH. The test compares raw NUL-delimited output with pinned Git and separately expected rows. The walkthrough shows excerpts from this run. The capture identity records the browser title and candidate digest. The replay below includes the build command.

M218 selects indexed names. M265 handles retained paths and M266 handles staged deletions. The new checker handles additions. The host merges records in byte order over the union of the HEAD and index names. An added file is reported even if its working copy subsequently disappears.

## Proof boundary

The [contract](../../linkedaddedstatus/specs/Lib.antt) and [kernel](../../linkedaddedstatus/src/lib.rt) check directory membership, the stage-zero row for the supplied path and ID, absence from every supplied HEAD name, and bounded path and body inputs. With an output buffer of path length plus four, success writes A, the working column, a space, the path and NUL. The working column is blank for equal bytes, M for a later edit and D for a missing copy. After correcting an import-order error, removing the HEAD absence check failed the intended [return proof](negative.log).

The host supplies complete observations, resolves objects, computes hashes, decompresses blobs, rechecks snapshots and combines rows. The wrapper parses packets and allocates buffers. This profile assumes stable private siblings, loose SHA-1 objects, a stage-zero v2 index, no filters or concurrent writers, and an existing directory at HEAD with 1–128 paths across both snapshots. Regular non-executable files are supported with paths up to 4,094 bytes and staged and working bodies up to 99,999 bytes.

## Results

All five comparisons matched Git byte for byte. A staged file containing a NUL byte reported `A `, then `AM` after a working edit and `AD` when removed from disk. The empty addition sorted first. Removing all 14 original paths while retaining both additions produced the expected 16 records. Both linked indexes stayed unchanged during status checks.

All 12 executables matched their verdicts. The comparison log records 258 hashes including 211 prior public inputs verified against the preceding snapshot. The harness rejected an existing HEAD name, incorrect directory, invalid stage mode, symlink and malformed packets. Separately, Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed 185 upstream cases and skipped 16.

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
COPYFILE_DISABLE=1 tar cf - loosepath directref headref currentbranch linkedbranch linkedstage linkedhead frames unframe looseread commits commitlink readhead linkedtree trees listtree oidcodec treepath largeblob linkedpath linkedshow bigstage indexheader indexentry indexrecords showfile bigstatus pathstatus bigwork stagediff addfile largewrite linkedstatus rebuild recursivetree dirstatus dirfiles linkedfiles linkedmultistatus linkeddirstatus linkeddeletedstatus linkedaddedstatus |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedaddedstatus/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedaddedstatus/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
