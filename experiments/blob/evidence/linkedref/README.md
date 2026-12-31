# M242 · Resolve shared branches from a linked worktree

[Walkthrough](demo.mp4) · [Test](../../linkedref/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedref/cli.py) runs `rev-parse --verify refs/heads/main` and other fully qualified local branch lookups with Git off PATH. In a disposable history of public experiments snapshots, M240 creates verified-git at the parent and M225 attaches review without checkout. The test uses pinned Git to move and restore main in that repository and compares exit status and stdout after each change.

## Proof boundary

The [contract](../../linkedref/specs/Lib.antt) and [kernel](../../linkedref/src/lib.rt) check both worktree links and the common directory record, exact concatenation of `refs/heads/` and a simple branch name, and the canonical loose SHA-1 ref line. Success returns the ID and LF. The [first proof attempt](first.log) stopped on misplaced imports. After moving them, bypassing the request path check failed only the intended [return proof](negative.log).

The host derives the expected paths from a trusted private sibling layout and supplies the bytes. It checks directories and opens regular files without following final symlinks. This assumes stable metadata, unambiguous local names and direct loose refs. Packed refs, symbolic branch chains, nested names and concurrent writes are outside this profile. Lookup does not establish object existence. The walkthrough uses excerpts from the logs.

## Results

All six executables matched their verdicts. The log records 129 SHA-256 hashes. Five lookups matched Git, including the missing branch with exit 128 and empty stdout. Review saw main move to its parent and back. The candidate refused mismatched names, incorrect namespaces, malformed links and ref lines, and a symbolic link. The primary HEAD, index and sibling metadata remained unchanged.

All 24 upstream cases passed against Git dec13ab65fd1479d0d70a320aeac692fd289dcf2.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock worktreeunlock newbranch linkednew lockedadd pastbranch linkedexisting linkedref |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedref/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedref/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t1503-rev-parse-verify.sh t2407-worktree-heads.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
