# M213 · Restore a staged file from linked history

[Walkthrough](demo.mp4) · [Build and comparisons](checked.log) · [Test](../../linkedpast/test.py) · [Upstream tests](upstream.log)

The [adapter](../../linkedpast/cli.py) accepts `--literal-pathspecs restore --staged --source=HEAD~N -- PATH` for a regular file present in the linked index and source tree. The [kernel](../../linkedpast/src/lib.rt) checks the requested depth against the chain depth. Its [contract](../../linkedpast/specs/Lib.antt) requires the exact root line computed by M212 from that revision. M207 checks the root and path request and each proposed batch. M186 checks metadata choices and M183 checks encoded entries. The adapter rechecks the linked HEAD, historical root, private index and lock before installation.

The host supplies a stable private sibling layout, filesystem observations, request parsing, packet wiring, complete batch coverage, SHA-1, zlib, locks and atomic replacement. The profile uses loose SHA-1 objects, simple branches or detached HEAD, depths 0–31, bounded single-parent commits and a stage-zero v2 index. The test uses disposable commits over public experiments trees. Packed objects, merges, concurrent changes and restoring absent files remain outside this profile.

## Results

For `site/build.mjs`, the 21,334-byte staged edit became the parent’s 21,207-byte script and then the tip’s 21,318-byte script. Both transitions matched Git using an alternate index, including all 2,349 raw entry records, stage listings and cached and working diff names. The 21,345-byte working edit and both sibling indexes stayed intact. The final staged diff was empty.

All 18 executables matched their verdicts. The log records 389 SHA-256 hashes and 69 upstream tests passed. The adapter refused a held lock, a sibling marker and excessive depth. The kernel refused mismatches in the source depth, root, ancestor and chain depth. The [negative control](negative.log) removes the requested depth check and leaves the return theorem open.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedpast/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedpast/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t2070-*sh t2072-*sh t1506-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
