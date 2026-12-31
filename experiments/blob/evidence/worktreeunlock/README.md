# M237 · Unlock one linked worktree at a time

[Walkthrough](demo.mp4) · [Test](../../worktreeunlock/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../worktreeunlock/cli.py) runs `worktree unlock review` and then `worktree unlock prior` with Git off PATH. In the disposable experiments repository, M236 creates the attached worktree’s lock with a reason and pinned Git locks the detached sibling without one. The test replaces the attached marker with an identical copy to exercise file identity checks. A fresh invocation reads that copy before unlocking. Git independently recreates and removes both locks in the same order.

## Proof boundary

The [contract](../../worktreeunlock/specs/Lib.antt) and [kernel](../../worktreeunlock/src/lib.rt) require both absolute links and the common directory record from M198, the exact administrative directory followed by `/locked`, and equal saved and current marker bytes. The explained case requires the M236 reason plus LF. The plain case requires empty reason and marker bytes. Removing the equality check failed the intended [return goal](negative.log).

The host supplies paths and records, validates the registry through M236, opens the directory and marker without following symlinks, and compares directory and file identities before unlinking by directory descriptor. The proof covers the supplied bytes. The final filesystem checks and removal are separate operations and require a stable private layout without concurrent writers. The profile uses simple sibling names, loose SHA-1 refs and printable ASCII reasons of at most 255 bytes without surrounding spaces. It excludes missing worktrees and noncanonical markers.

## Results

All seven executables matched their verdicts. The log records 104 SHA-256 hashes. Three pinned Git scripts passed all 72 tests.

All seven listings matched Git byte for byte. With both locks the listing measured 378 bytes. Unlocking review left the detached marker’s contents and inode unchanged and produced 355 bytes. Unlocking prior restored the original 348 bytes. The primary HEAD, refs, index and sibling metadata matched their initial snapshots.

The adapter refused the primary, missing and already unlocked siblings, unsafe names, symlinks and malformed markers. The proof-backed checker rejected crossed paths, incorrect links, a wrong reason and changed bytes. The host rejected a replacement inode even with identical contents.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock worktreeunlock |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/worktreeunlock/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/worktreeunlock/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2402-worktree-list.sh t2403-worktree-move.sh t2407-worktree-heads.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
