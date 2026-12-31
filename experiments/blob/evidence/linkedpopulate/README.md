# M217 · Populate working files from a checked linked index

[Walkthrough](demo.mp4) · [Build and comparisons](checked.log) · [Test](../../linkedpopulate/test.py) · [Upstream tests](upstream.log)

The [adapter](../../linkedpopulate/cli.py) accepts up to 128 NUL-terminated names for `checkout-index -z --stdin` in a private linked checkout. M216 populates its missing index first. M198 reads stage zero and M142 reads the corresponding loose blobs. The [kernel](../../linkedpopulate/src/lib.rt) checks each request against a regular stage row and validates its literal path and delimiter. Its [contract](../../linkedpopulate/specs/Lib.antt) gives the requested path itself as the destination and preserves every supplied body byte. The [negative control](negative.log) removes the name comparison and leaves the return theorem open.

All requested blobs and destinations are checked before creation. The host opens parent directories without following symlinks and creates files exclusively. This profile assumes stable private directories on a case-sensitive filesystem, simple loose SHA-1 storage and non-executable regular files under 100,000 bytes. The host supplies the name list, ID-to-blob wiring, filesystem observations, SHA-1, zlib, process wiring and writes. Permissions are private. There is no overwrite, filter processing, index refresh or rollback after a write failure.

## Regression

The [first run](first.log) matched every file and passed Git’s quiet diff, then failed the index preservation check. In a separate disposable repository, pinned Git changed a stat-zero index during `diff --quiet` even with `GIT_OPTIONAL_LOCKS=0`. The revised test checks the linked indexes immediately after population and gives each Git comparison a fresh copy of the original index. Both runs used identical checked binaries.

## Results

The 2,349-entry index supplied 14 decoder files and `site/build.mjs`. All 67,553 bytes matched Git’s prefixed checkout and Git found no diff at those working paths. Only Git’s quiet diff changed its comparison index. Repeating the checked checkout preserved all 15 files and all three indexes.

The adapter refused a symlink parent and an occupied final path before creating the earlier decoder files. Invalid requests, delimiters and stage rows were rejected. All 14 executables matched their verdicts. The successful run recorded 398 SHA-256 hashes. Upstream tests had 22 passes and two filesystem-specific skips.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow linkedpopulate |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedpopulate/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedpopulate/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t2005-checkout-index-symlinks.sh t2006-checkout-index-basic.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
