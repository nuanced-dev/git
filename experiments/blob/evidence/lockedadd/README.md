# M238 · Create a locked worktree on a new branch

[Walkthrough](demo.mp4) · [Test](../../lockedadd/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../lockedadd/cli.py) runs `worktree add --no-checkout --lock --reason "hold for review" -b verified-git review HEAD` with Git off PATH. It creates a second sibling with the default reason. The simple names designate siblings of a primary directory named repo. Pinned Git runs the corresponding commands with absolute paths in an independent copy of the disposable experiments history. The test normalizes temporary directory prefixes across repositories and compares the entire listing directly against Git within the candidate repository.

## Proof boundary

The [contract](../../lockedadd/specs/Lib.antt) and [kernel](../../lockedadd/src/lib.rt) require the M228 branch and sibling registration checks and the M237 lock checks on the same supplied links and administrative directory. The lock path must end in the exact /locked suffix, and the expected and observed marker must agree with the supplied reason followed by LF. Substituting the expected marker for the observed one failed the intended [proof goal](negative.log).

The host selects the default reason, checks occupancy, calls M236 to encode the marker, checks the proposed records and invokes M228 to create the branch and register the worktree. It creates the lock exclusively and checks the installed records again. The host supplies records, handles filesystem access and trusts hashing and decompression. This assumes a stable private sibling layout with no concurrent writers, hooks or reflogs, simple names, an attached primary and loose SHA-1 refs. Reasons are 1–255 printable ASCII bytes without surrounding spaces. Registration and lock creation are separate writes. A late failure can leave a branch or unlocked worktree behind.

## Results

All nine executables matched their verdicts. The log records 122 SHA-256 hashes. The first branch ref, five worktree metadata files and resolved HEAD matched Git after normalizing temporary paths. Only the .git link appeared in the working directory. The explicit reason produced 16 marker bytes and the default `added with --lock` produced 18, including the final LF.

Four full listings matched Git across both registrations and two successive M237 unlocks. The first unlock left the second lock intact. Both new branch refs survived. The primary HEAD, main branch and index stayed unchanged. Invalid reasons, occupied destinations, held locks and inconsistent supplied records were refused.

All 309 tests in the four pinned Git worktree scripts passed with no skips. These scripts exercise Git itself. The separate comparison above exercises the candidate.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock worktreeunlock newbranch linkednew lockedadd |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/lockedadd/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/lockedadd/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2400-worktree-add.sh t2402-worktree-list.sh t2403-worktree-move.sh t2407-worktree-heads.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
