# M264 · Report status for a variable selection of tracked paths

[Walkthrough](demo.mp4) · [Test](../../linkedmultistatus/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedmultistatus/cli.py) handles `git --literal-pathspecs status --porcelain=v1 -z --untracked-files=no -- <paths>` for 1–128 distinct literal files tracked in both HEAD and the linked index. Git sets up disposable worktrees from two public experiments snapshots. The candidate runs with Git off PATH. The test compares raw output with pinned Git and independently expected records, then checks index preservation. The walkthrough uses excerpts from the log.

## Proof boundary

The [contract](../../linkedmultistatus/specs/Lib.antt) and [kernel](../../linkedmultistatus/src/lib.rt) check equal-length sequences of requests and stage records. Each path must strictly exceed its predecessor in byte order, starting above the empty path. The request must use the common tree line and the stage row must identify that path and index ID. Each recursive call consumes one request. After supplying this termination measure, removing the binding check failed the intended [return proof](negative.log).

The per-file renderer checks the two status columns, the clean omission rule and exact emitted row with a buffer of path length plus four. The host supplies the selection, sorts paths, observes HEAD, index and working files, traverses trees, hashes and decompresses objects, and rechecks snapshots. The Rust wrapper parses fields, pairs observations, allocates buffers and concatenates rows before writing. These steps remain trusted. This profile assumes stable private siblings, loose SHA-1 objects, a stage-zero v2 index, regular non-executable files or missing working files, no filters or concurrent writers, paths up to 4,094 bytes, bodies up to 99,999 bytes and packets up to 27,000,000 bytes.

## Results

Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` separately passed 133 upstream cases and skipped 10.

All 12 comparisons with Git matched byte for byte across selections of one to four real files. Reversing the arguments preserved output order. The four-path deletion case reported `MM`, `M `, ` D` and `MD` in one response. Both linked indexes stayed unchanged. A separate synthetic packet exercised 128 rows. The harness rejected symlinks, duplicates, missing stage rows, a corrupted checksum, out-of-order paths and malformed packets without partial output.

All eight executables matched their verdicts. The comparison log records 206 hashes, including 171 prior public inputs verified against the preceding snapshot.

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
COPYFILE_DISABLE=1 tar cf - loosepath directref headref currentbranch linkedbranch linkedstage linkedhead frames unframe looseread commits commitlink readhead linkedtree trees listtree oidcodec treepath largeblob linkedpath linkedshow bigstage indexheader indexentry indexrecords showfile bigstatus pathstatus bigwork stagediff addfile largewrite linkedstatus rebuild linkedmultistatus |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedmultistatus/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedmultistatus/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
