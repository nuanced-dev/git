# M265 · Report tracked changes inside a linked directory

[Walkthrough](demo.mp4) · [Test](../../linkeddirstatus/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkeddirstatus/cli.py) handles `git --literal-pathspecs status --porcelain=v1 -z --untracked-files=no -- blob/trees/` in a disposable linked checkout of the public experiments subtree. Git prepares the worktrees. The candidate runs with Git off PATH. The harness compares raw NUL-delimited results against pinned Git and independently expected rows. The walkthrough uses log excerpts.

M218 selects the directory from the linked index. The adapter also resolves the directory in HEAD and compares its recursively listed names with that selection. It refuses staged additions or removals in the directory. Working file deletions are supported. This profile requires a canonical trailing-slash directory, 1–128 tracked regular non-executable files, paths up to 4,094 bytes, stage and working bodies up to 99,999 bytes and a packet up to 28,000,000 bytes.

## Proof boundary

The [contract](../../linkeddirstatus/specs/Lib.antt) and [kernel](../../linkeddirstatus/src/lib.rt) require each supplied name to lie below the directory at a slash boundary, have a NUL terminator and match the corresponding request. Both sequences must end together. M264 checks strict byte order and binds each request and stage record to a common tree line and the corresponding path. Its per-file renderer checks the status columns and exact emitted row. Removing directory membership failed the intended [return proof](negative.log).

The host supplies complete observations, connects the selected names to the index and HEAD traversal, computes hashes, decompresses loose objects and rechecks snapshots. The Rust wrapper parses the packet, allocates buffers and assembles output. These steps remain trusted. The test assumes stable private siblings, loose SHA-1 objects, a stage-zero v2 index, no filters and no concurrent writers.

## Results

All five comparisons matched Git byte for byte for 14 tracked files under `blob/trees/`. An outside edit and an untracked file inside the directory left the report empty. The mixed case showed `MM` for main.rs, ` D` for read.rs and ` M` for src/lib.rt. Both linked indexes were preserved. The harness rejected a symlink, invalid directory arguments, staged additions and removals, partial prefixes, mismatched names, reversed order and missing records.

All ten executables matched their verdicts. The log records 238 hashes, including 197 prior public inputs verified against the preceding snapshot. Separately, Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed 133 upstream cases and skipped 10.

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
COPYFILE_DISABLE=1 tar cf - loosepath directref headref currentbranch linkedbranch linkedstage linkedhead frames unframe looseread commits commitlink readhead linkedtree trees listtree oidcodec treepath largeblob linkedpath linkedshow bigstage indexheader indexentry indexrecords showfile bigstatus pathstatus bigwork stagediff addfile largewrite linkedstatus rebuild recursivetree dirstatus dirfiles linkedfiles linkedmultistatus linkeddirstatus |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkeddirstatus/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkeddirstatus/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
