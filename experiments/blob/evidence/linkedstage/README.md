# M198 · List a linked worktree’s staged files

[Watch the walkthrough](demo.mp4) or inspect the [Git comparisons](checked.log) and [test](../../linkedstage/test.py).

Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 created two disposable linked worktrees without checkout at adjacent public experiments snapshots. Each candidate `ls-files -sz` invocation matched Git byte for byte and preserved the selected index.

| Worktree and state | Rows | Bytes |
| --- | ---: | ---: |
| review before read-tree | 0 | 0 |
| review at the attached tip | 2,349 | 191,853 |
| prior at the detached parent | 2,336 | 190,768 |
| review after Git removed blob/trees/src/lib.rt from that index | 2,348 | 191,781 |
| prior after the removal in review | 2,336 | 190,768 |

The decoder remained staged in prior. Its index bytes stayed identical, as did the primary HEAD and index. Forged links, a wrong common directory, a corrupted checksum and an index symlink produced no listing and a nonzero exit.

## Proof and limits

The [kernel](../../linkedstage/src/lib.rt) proves acceptance exactly when the [reciprocal links](../linkedbranch/README.md) match the supplied paths and commondir contains [the exact relative path and LF](../../linkedstage/specs/Lib.antt). Omitting the commondir check [failed verification](negative.log). The [adapter](../../linkedstage/cli.py) runs this check before reading the worktree index and invoking the [M157 reader](../bigstage/README.md). An absent index yields an empty listing.

The host supplies the expected absolute paths, selects the index, checks its SHA-1 trailer and connects the executables. These steps, filesystem stability, packet framing, batch iteration and the toolchain remain trusted. The layout requires sibling worktrees under a private parent with the primary checkout named repo and simple worktree names matching their administrative names. The reader supports regular stage-zero files in a v2 index up to 1 MiB with at most one optional TREE cache.

Both executables matched their verdicts. All 64 source hashes matched. The [upstream Git tests](upstream.log) passed 27 cases.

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
COPYFILE_DISABLE=1 tar cf - loosepath directref headref currentbranch linkedbranch showfile oidcodec indexheader indexentry indexrecords bigstage linkedstage |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedstage/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedstage/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t3002-*sh t3004-*sh t3006-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
