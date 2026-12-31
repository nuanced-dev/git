# M214 · Compare a staged file with linked history

[Walkthrough](demo.mp4) · [Build and comparisons](checked.log) · [Test](../../linkeddiff/test.py) · [Upstream tests](upstream.log)

The [adapter](../../linkeddiff/cli.py) handles `--literal-pathspecs diff --cached --name-status -z --no-renames HEAD~N -- PATH` for a regular file present in the selected tree and at stage zero. M213 resolves the historical root. M198 reads the linked index. The [kernel](../../linkeddiff/src/lib.rt) uses M205 to bind the root request and stage row to the same literal path. Its [contract](../../linkeddiff/specs/Lib.antt) requires two 40-byte IDs. Equal IDs return code zero, which the executable maps to empty stdout. Different IDs produce exactly `M`, NUL, the path and NUL. The adapter checks both observations again before emitting output.

The host supplies a stable private sibling layout, revision and packet parsing, filesystem observations, process wiring, SHA-1 and zlib. It feeds the ID returned by tree traversal to the comparison. The test uses disposable history over public experiments trees. This profile assumes loose SHA-1 objects, simple branches or detached HEAD, depths 0–31, bounded single-parent commits and regular 100644 files. Additions, deletions, renames, mode changes, merges and packed objects remain outside the profile.

## Observed results

All seven comparisons matched pinned Git. The review index initially matched the tip and differed from the parent. The detached index matched its own tip. After staging a third version of `site/build.mjs` with M206 and placing the parent’s bytes on disk, both cached comparisons reported a modification. After M213 restored the parent into the index, only the tip comparison reported a modification. The comparisons preserved the three indexes and the working file.

All 19 executables matched their verdicts. The build log records 408 SHA-256 hashes. All 118 upstream tests passed. The kernel rejected changes to the supplied stage ID, path, root, row name and terminator. Removing the shared path check left the return theorem open in the [negative control](negative.log).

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedshow linkedstatus linkeddiff |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkeddiff/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkeddiff/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t4000-*sh t4002-*sh t4044-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
