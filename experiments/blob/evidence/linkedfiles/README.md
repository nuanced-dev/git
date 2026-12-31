# M218 · Select linked checkout paths from checked stage rows

[Walkthrough](demo.mp4) · [Build and comparisons](checked.log) · [Test](../../linkedfiles/test.py) · [Upstream tests](upstream.log)

In a fresh linked checkout, M216 creates the index. The [adapter](../../linkedfiles/cli.py) then runs the equivalent of `--literal-pathspecs ls-files -z -- blob/trees site/build.mjs`. The test passes its exact output to M217’s `checkout-index -z --stdin`. All three commands run with Git off PATH before the first reference listing. Pinned Git sets up the disposable history and linked worktrees and later provides the comparisons.

The [kernel](../../linkedfiles/src/lib.rt) checks the path and ID against a complete stage-zero record with M199 before applying M171’s literal file or directory match. The [contract](../../linkedfiles/specs/Lib.antt) and executable postconditions require an exact path and NUL for a match and unchanged output storage otherwise. The executable buffers the names until the last record passes. Removing stage validation leaves the return theorem open in the [negative control](negative.log).

The proof covers each supplied row. The host supplies stable private directories, full listing coverage, request parsing, ordering and deduplication across queries, filesystem operations, SHA-1, zlib and process wiring. This profile uses a v2 index of regular 100644 files, literal paths and loose SHA-1 storage. Checkout handles up to 128 absent files on a case-sensitive filesystem, without rollback on write failure.

## Observed results

The 2,349-entry review index yielded a 335-byte list of 15 paths for `blob/trees` and `site/build.mjs`. The checkout matched Git across all 67,553 bytes. Git’s quiet diff passed on a copy of the index. All three original indexes stayed intact. The overlapping queries, component boundary, detached source directory and 2,339-path `blob` query also matched Git.

The executable refused a wrong name, ID, stage path or terminator after a valid record without emitting partial output. All 15 executables matched their verdicts. The log records 411 SHA-256 hashes. Upstream tests recorded 37 passes and two filesystem-specific skips.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow linkedpopulate linkedfiles |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedfiles/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedfiles/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t2005-checkout-index-symlinks.sh t2006-checkout-index-basic.sh t3002-ls-files-dashpath.sh t3004-ls-files-basic.sh t3012-ls-files-dedup.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
