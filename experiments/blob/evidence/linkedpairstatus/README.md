# M257 · Report two tracked files in path order

[Walkthrough](demo.mp4) · [Test](../../linkedpairstatus/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedpairstatus/cli.py) handles two distinct literal paths in a linked checkout. The operation under test is

```sh
git --literal-pathspecs status --porcelain=v1 -z --untracked-files=no -- site/build.mjs blob/recursivetree/main.rs
```

Git sets up two public experiments snapshots, linked worktrees, indexes and staged edits. The candidate runs with Git off PATH. The harness independently compares raw output with Git and expected bytes in both argument orders. The walkthrough shows log excerpts with escaped NUL delimiters.

## Proof boundary

The [contract](../../linkedpairstatus/specs/Lib.antt) and [kernel](../../linkedpairstatus/src/lib.rt) require strictly increasing bytewise paths, two tree requests sharing one root and matching stage records. Each render uses a path-length-plus-four buffer. The proved columns reflect HEAD versus index IDs and staged versus working bytes or absence. Clean rows are suppressed and emitted rows have exact porcelain bytes. Dropping the second binding failed only the intended [return proof](negative.log).

The host sorts requests, reads and rechecks observations, resolves IDs and supplies object hashes and decompression. The Rust wrapper parses the packet and concatenates emitted rows after both succeed. These steps and the filesystem remain trusted. This profile assumes a stable private layout, a stage-zero v2 index, loose SHA-1 objects, two non-executable regular files tracked at HEAD and in the index, and no filters or renames. Working files may be absent. Staged and working contents are limited to 99,999 bytes each.

## Results

All 12 byte comparisons matched Git. Each argument order produced the same output for clean files, a site-only edit, both files edited, Rust staged, Rust changed again and a staged site edit followed by deletion. The last case reported `MM` for Rust and `MD` for the site. Both linked indexes stayed unchanged during status checks.

The adapter refused a symlink, duplicate path, missing stage entry and bad index checksum. The executable refused reversed or duplicate records and malformed inputs without emitting partial output. All eight executables matched their verdicts. The log records 200 SHA-256 hashes. Against Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`, 133 upstream tests passed and ten skipped.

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
COPYFILE_DISABLE=1 tar cf - loosepath directref headref currentbranch linkedbranch linkedstage linkedhead frames unframe looseread commits commitlink readhead linkedtree trees listtree oidcodec treepath largeblob linkedpath linkedshow bigstage indexheader indexentry indexrecords showfile bigstatus pathstatus bigwork stagediff addfile largewrite linkedstatus linkedpairstatus |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedpairstatus/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedpairstatus/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
