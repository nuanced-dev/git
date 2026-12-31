# M232 · Populate a detached worktree at the primary revision

[Walkthrough](demo.mp4) · [Test](../../linkeddetach/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkeddetach/cli.py) runs `worktree add --detach review HEAD` with Git off PATH. The simple name review designates a sibling of the primary directory named repo. Pinned Git prepares two disposable copies of the public experiments history and runs the reference command with an absolute destination in the second copy. The candidate registers a detached worktree through M224, builds its private index through M216 and checks out the files through M230.

## Proof boundary

The [contract](../../linkeddetach/specs/Lib.antt) and [kernel](../../linkeddetach/src/lib.rt) bind the attached primary HEAD and detached sibling HEAD to the same commit and return its canonical root tree ID line. Removing the detached HEAD check failed the intended [proof goal](negative.log). The host rechecks the revision and root around index installation.

The host supplies records, enumerates files, performs filesystem operations, hashes and decompresses objects and invokes the checked programs. The private layout assumes stable directories, no concurrent writers, no hooks, reflogs or filters, simple branch names, loose SHA-1 objects and refs, a version 2 index up to 1 MiB and ordinary 100644 files up to 64 MiB combined. Late failure can leave a partial checkout. The comparison covers staged paths, modes and IDs. Index stat fields and cache extensions can differ.

## Observed results

All 17 executables matched their verdicts byte for byte. The comparison log records 425 SHA-256 hashes. The [first test run](first.log) called Git show-ref while the test still had a malformed packed-refs marker in place. Git exited 128. The corrected harness removes that marker before checking the refs and reuses the same verified binaries.

The four upstream scripts exercised pinned Git with 259 passes and two skips. The candidate refused missing or detached source HEAD, a tree in place of a commit, packed refs, unsafe names, held locks, occupied destinations and inconsistent revision inputs.

The candidate created a detached sibling with Git off PATH. The detached HEAD, root tree and worktree listing matched the independent Git checkout after normalizing temporary paths. All 2,349 staged entries matched, as did all 2,349 files by path, permission bits and content across 36,863,141 bytes. Git reported a clean diff on an index copy. Repeating the operation failed safely and preserved the primary HEAD, main branch and both indexes.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedcreate linkeddetach |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkeddetach/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkeddetach/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2400-*sh t2407-worktree-heads.sh t2005-checkout-index-symlinks.sh t2006-checkout-index-basic.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
