# M222 · Check out the committed decoder in a fresh linked worktree

[Walkthrough](demo.mp4) · [Build and comparisons](checked.log) · [Test](../../linkedrecheckout/test.py) · [Upstream tests](upstream.log)

The test repeats [M221](../linkedcycle/README.md) in a disposable repository, staging one decoder edit and leaving a second in the working file. Git creates an empty detached sibling at the resulting child commit with `worktree add --no-checkout`. M216 creates its private index. M218 selects the package and M217 populates the working files. M205 checks the decoder status in both worktrees. Git is off PATH for these candidate commands.

Git builds its reference commit using a separate index and an object store copied before staging. The test compares the new stage listing, selected paths and every package file against that reference. It also compares literal status with Git in the new worktree.

The [contract](../../linkedrecheckout/specs/Lib.antt) and [kernel](../../linkedrecheckout/src/lib.rt) require identical stage-zero records bound to the same path and ID. The staged, committed and newly checked-out bodies must agree exactly. The original working version must differ. Removing the comparison with the new copy leaves the return theorem open in the [negative control](negative.log).

The proof covers supplied records and bodies. The host supplies their provenance and order, complete enumeration, process wiring, stable private directories, locking, SHA-1, zlib and the toolchain. The run uses loose SHA-1 storage, regular files and version 2 indexes, with reflogs disabled. It checks out a selected package and leaves other tracked paths unpopulated. Concurrent writers and crash recovery remain outside the profile.

## Observed results

The new checkout matched Git across 14 package files totaling 46,251 bytes and all 2,349 stage entries. The decoder was clean at 11,284 bytes. The original working file retained its second edit at 11,299 bytes. All four indexes stayed intact after the sibling index was created.

Git independently produced the same 219-byte child commit `74110dcf52c5491e4d0a67ff8f1c8fe452c2bddd`. Strict fsck passed. The checker refused a stale object ID, a mismatched path, a one-byte change, the original working version substituted for the copy, and loss of the distinction between working versions.

All 37 executables matched their verdicts. The log records 609 SHA-256 hashes. Seven upstream scripts recorded 512 passes and 22 skips.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow linkedpopulate linkedfiles bigstatus linkedstatus linkedwrite linkedcommit bigadvance linkedadvance linkedcycle linkedrecheckout |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedrecheckout/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedrecheckout/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t2005-*sh t2006-*sh t1400-*sh t1100-*sh t3700-*sh t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
