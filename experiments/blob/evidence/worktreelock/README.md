# M236 · Lock a linked worktree and list the reason

[Walkthrough](demo.mp4) · [Test](../../worktreelock/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../worktreelock/cli.py) runs `worktree lock --reason "hold for review" review` on an attached sibling and `worktree lock prior` on a detached sibling with Git off PATH. The disposable repository uses two public experiments snapshots. Pinned Git reads each lock, unlocks the sibling and recreates the lock independently on the same path. The test compares marker bytes and the full output of `worktree list --porcelain -z`.

## Proof boundary

The [contract](../../worktreelock/specs/Lib.antt) and [kernel](../../worktreelock/src/lib.rt) specify both outputs given adequate space. A supplied reason goes into the marker with a final LF and into the listing after a space. With no reason the marker is empty and the field contains only `locked`. Both records end with two NUL bytes. The [negative control](negative.log) changed the last NUL to LF in the reason-bearing record and failed that output goal alone.

The host selects the case, supplies the M235 record without its final NUL, checks the registry before writing and creates the marker exclusively. It handles filesystem access, enumeration and ordering. The profile assumes a stable private sibling layout with loose SHA-1 refs, simple names and at most 128 worktrees including the primary. Reasons are limited to 255 printable ASCII bytes without surrounding spaces. Git trims surrounding whitespace when listing. This adapter rejects it. A write failure can leave a partial marker. Git performs the unlock operations.

## Verification

The [first run](first.log) stopped while copying a helper into a missing test directory. After creating that directory, the harness reused the binaries. All six executables matched their verdicts. The log records 95 SHA-256 hashes. Three upstream Git scripts passed all 72 tests.

All seven listings matched Git byte for byte. The review marker was 16 bytes and the prior marker was empty. After Git unlocked both, the listing returned to its original 348 bytes. Duplicate locks preserved existing marker contents. The candidate refused the primary, absent siblings, symlinks, invalid reasons and malformed markers. The final primary HEAD, branch refs, index and sibling metadata matched their saved copies.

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
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread trees listtree oidcodec treepath largeblob loosewrite largewrite \
  showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite \
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/worktreelock/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/worktreelock/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2402-worktree-list.sh t2403-worktree-move.sh t2407-worktree-heads.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
