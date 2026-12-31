# M243 · Resolve shared branch trees

[Walkthrough](demo.mp4) · [Test](../../linkedreftree/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedreftree/cli.py) runs `rev-parse --verify refs/heads/main^{tree}` from a linked worktree with Git off PATH. In a disposable history of public experiments snapshots, M240 creates verified-git at the parent and M225 attaches review without checkout. Pinned Git moves and restores main in the disposable repository. The test compares exit status and stdout with Git at each step.

## Proof boundary

The [contract](../../linkedreftree/specs/Lib.antt) and [kernel](../../linkedreftree/src/lib.rt) check the M242 worktree links, qualified branch path and canonical ref line. M203 uses that same line to check the supplied commit path, digest and frame. Success yields its root ID followed by LF. Bypassing shared branch validation failed only the intended [return proof](negative.log).

The host parses the tree suffix, chooses files, supplies SHA-1 digests, inflates loose objects, checks the root object type through the loose reader and rereads the branch. The profile assumes a stable private sibling layout, unambiguous simple branch names, direct loose SHA-1 refs and bounded loose objects. It excludes replacement objects, packed refs, symbolic branch chains and concurrent writes. It does not traverse the returned tree. The walkthrough uses excerpts from the comparison and proof logs.

## Results

All six executables matched their verdicts. The comparison log records 142 SHA-256 hashes. Six lookups matched Git, including exit 128 for a missing branch. Moving main to the parent produced the same root as verified-git. Restoring main returned the original root.

The candidate refused a missing commit, a valid parent object substituted at the tip path, extra compressed data, inconsistent links and malformed refs. Restoring the original commit restored successful lookup. The primary HEAD, index and sibling metadata remained unchanged. All 41 upstream tests passed against Git dec13ab65fd1479d0d70a320aeac692fd289dcf2.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock worktreeunlock newbranch linkednew lockedadd pastbranch linkedexisting linkedref linkedreftree |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedreftree/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedreftree/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t1503-rev-parse-verify.sh t1511-rev-parse-caret.sh t2407-worktree-heads.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
