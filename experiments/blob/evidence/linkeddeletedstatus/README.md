# M266 · Report staged deletions even when working copies remain

[Walkthrough](demo.mp4) · [Test](../../linkeddeletedstatus/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkeddeletedstatus/cli.py) implements a bounded `git --literal-pathspecs status --porcelain=v1 -z --untracked-files=no --no-renames -- blob/trees/`. Git prepares disposable linked worktrees from two public experiments snapshots. The harness uses `update-index --force-remove` to stage deletions, runs the candidate with Git off PATH and compares raw output with pinned Git and independently expected rows. The walkthrough presents log excerpts.

M218 selects index names. M265 traverses the directory at HEAD and checks the remaining staged paths. Each HEAD path missing from the selected index gets a deletion record regardless of whether its working copy survives. With untracked files hidden, that copy has no effect on the second column. A missing working file still in the index has a different meaning and appears in the second column.

## Proof boundary

The [contract](../../linkeddeletedstatus/specs/Lib.antt) and [kernel](../../linkeddeletedstatus/src/lib.rt) require directory membership, an exact request for the supplied tree and path, absence from every supplied index name, and a valid status path. Given a buffer of path length plus four, success writes `D`, two spaces, the literal path and NUL. Removing the absence check failed the intended [return proof](negative.log).

The host supplies complete HEAD and index observations, connects paths to objects, computes hashes, decompresses objects, rechecks snapshots and merges records in HEAD path order. The Rust wrapper parses packets and allocates buffers. This run assumes stable private siblings, no filters or concurrent writers, loose SHA-1 objects and a stage-zero v2 index. The canonical trailing-slash directory must contain 1–128 regular non-executable paths at HEAD. Retained indexed paths follow M265 limits. Staged additions are refused.

## Results

The [first build](first.log) left an unproved return condition when using the generic status renderer's emission flag. The revised kernel validates the same bounded path and writes the fixed deletion prefix, name and terminator directly. The negative control was repeated on the revised kernel.

Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` separately passed 133 upstream cases and skipped 10.

All five comparisons matched Git byte for byte. The staged deletion of read.rs produced the same record with the original copy, a rewritten copy and no copy. A nested deletion and removal of all 14 directory entries also matched. Status left both linked indexes unchanged. The checker rejected a path still in the index, a partial prefix, an incorrect tree request and malformed packets.

All eleven executables matched their verdicts. The comparison log records 248 hashes, including 204 prior public inputs verified against the preceding snapshot.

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
COPYFILE_DISABLE=1 tar cf - loosepath directref headref currentbranch linkedbranch linkedstage linkedhead frames unframe looseread commits commitlink readhead linkedtree trees listtree oidcodec treepath largeblob linkedpath linkedshow bigstage indexheader indexentry indexrecords showfile bigstatus pathstatus bigwork stagediff addfile largewrite linkedstatus rebuild recursivetree dirstatus dirfiles linkedfiles linkedmultistatus linkeddirstatus linkeddeletedstatus |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkeddeletedstatus/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkeddeletedstatus/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
