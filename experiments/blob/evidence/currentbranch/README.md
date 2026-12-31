# M196 · Print the current branch

[Watch the walkthrough](demo.mp4) or inspect the [Git comparisons](checked.log) and [test](../../currentbranch/test.py).

The candidate implements `git branch --show-current` for canonical HEAD files. The disposable repository uses two public experiments trees. All eight calls matched Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 byte for byte and preserved HEAD.

* Before and after main acquired its first tip, both programs printed `main` and a newline.
* Attached tests covered verified-git with a same-named tag, review-2, a one-byte name and a 63-byte name.
* Detached at each snapshot, both programs succeeded with zero output bytes.
* Eight malformed or unsupported inputs and a symlink produced no output and a nonzero exit from the adapter.

## Proof and limits

The [kernel](../../currentbranch/src/lib.rt) uses the [HEAD decoder](../../headref/src/lib.rt) and returns a borrowed slice. For symbolic HEAD it proves the slice equals the [short branch name plus LF](../../currentbranch/specs/Lib.antt). For a canonical detached ID it proves successful empty output. Rejection also returns an empty slice. Starting the slice one byte too early [failed verification](negative.log).

The [adapter](../../currentbranch/cli.py) assumes a stable, ordinary SHA-1 repository with a real .git directory and a regular HEAD file. Branches are direct or unborn, with names of 1 to 63 lowercase ASCII letters, digits or hyphens starting with a letter. The command reads only HEAD. It does not verify object existence or follow chained symbolic refs. Linked worktrees, hierarchical names and alternate ref storage are outside scope. Host I/O, the Rust driver and the verification toolchain remain trusted.

The executable matched the full verdict byte for byte. All 26 source hashes matched. The separate [upstream branch output tests](upstream.log) passed 40 cases and skipped one TTY case.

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
COPYFILE_DISABLE=1 tar cf - loosepath directref headref currentbranch |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/currentbranch/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/currentbranch/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t3203-branch-output.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
