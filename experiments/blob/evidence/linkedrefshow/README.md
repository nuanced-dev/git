# M245 · Read committed files across shared branches

[Walkthrough](demo.mp4) · [Test](../../linkedrefshow/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedrefshow/cli.py) runs `show refs/heads/main:site/build.mjs` and related literal requests with Git off PATH. The test uses a disposable repository with two public experiments snapshots. M240 creates verified-git at the parent and M225 attaches review without checkout. The test puts a draft at the requested working path and uses pinned Git to move and restore main.

## Proof boundary

The [contract](../../linkedrefshow/specs/Lib.antt) and [kernel](../../linkedrefshow/src/lib.rt) check the original argument against the supplied branch, colon and literal path. M204 checks that the resolved tree request contains the canonical root ID and the same path. Omitting the literal path comparison failed the intended [return proof](negative.log).

The host splits the argument, invokes M243 for the qualified branch, supplies its returned root line, walks the tree with the checked component reader, invokes M229 for the blob and rechecks the root. File selection, digest computation, inflation and sequencing remain trusted. The profile assumes a stable private sibling layout, simple fully qualified loose branches, loose SHA-1 objects and regular files. It excludes replacement objects, filters, concurrent changes and directory display. The walkthrough presents excerpts from the logs.

## Results

All ten executables matched their verdicts. The comparison log records 198 SHA-256 hashes. Eight comparisons matched Git. The site source measured 21,318 bytes at the tip and 21,207 bytes at the parent. Moving and restoring main reproduced the two versions. The 1,527-byte recursive tree reader was present only at the tip. The missing parent path and unknown branch returned exit 128 and empty stdout. All 1,512,975 bytes of the binary video matched.

The candidate rejected incorrect delimiters, branches, roots, paths and directory requests. The local draft, primary index and sibling metadata were preserved. All 30 upstream tests passed against Git dec13ab65fd1479d0d70a320aeac692fd289dcf2.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock worktreeunlock newbranch linkednew lockedadd pastbranch linkedexisting linkedref linkedreftree linkedrefshow |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedrefshow/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedrefshow/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t7007-show.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
