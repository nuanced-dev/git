# M228 · Create a branch and register its worktree in one command

[Walkthrough](demo.mp4) · [Test](../../linkednew/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkednew/cli.py) runs `worktree add --no-checkout -b verified-git review HEAD` with Git off PATH. The simple sibling name is relative to the primary repository’s parent. Pinned Git sets up two disposable copies of the same public experiments snapshots and runs the equivalent command with an absolute sibling path in the reference copy.

The [contract](../../linkednew/specs/Lib.antt) and [kernel](../../linkednew/src/lib.rt) require M227 branch creation and M225 attachment to agree on the same target name and proposed ref bytes. This binds the attached source HEAD and its supplied loose ref to the new symbolic HEAD and checks the supplied pointer, backlink and common directory line. Removing the sibling checks left the intended [return goal](negative.log) open.

The host checks for occupied destinations before creating the branch, then registers the worktree. The proof covers the supplied records. Path derivation, availability checks, filesystem operations, hashing, compression and process wiring remain trusted. The profile assumes a stable private layout with a primary named repo, no concurrent writers, simple names, valid loose SHA-1 commits and refs, default branch configuration, no hooks and no reflogs. An I/O failure after branch installation may leave the branch or partial registration. The command leaves working files and index creation for later.

## Observed results

All five executables matched their verdicts byte for byte. The log includes 87 SHA-256 hashes. Both repositories had the same 41-byte branch ref, show-ref output and resolved linked HEAD. The four metadata files and worktree listing matched after normalizing the two temporary root paths. The primary HEAD, main branch and index stayed unchanged.

An occupied worktree, symlink or reserved administrative directory left the new branch absent. An existing branch left the requested sibling absent. The executable rejected a different revision, incorrect names, bad links and a sibling HEAD pointing at the primary branch.

Pinned Git passed 446 upstream tests with no skips across t2400 (237), t2407 (12) and t3200 (197). These scripts exercise Git itself. The separate differential test above compares the candidate with Git.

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
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread directref headref currentbranch linkedbranch linkedstage linkedhead linkedattach newbranch linkednew |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkednew/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkednew/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2400-*sh t2407-*sh t3200-branch.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
