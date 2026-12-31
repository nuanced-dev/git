# M220 · Stage and unstage a decoder edit in a checked linked checkout

[Walkthrough](demo.mp4) · [Build and comparisons](checked.log) · [Test](../../linkededit/test.py) · [Upstream tests](upstream.log)

The review worktree starts without files or a private index. M216 creates that index, M218 lists the decoder paths and M217 checks them out. The test edits `blob/trees/src/lib.rt`, stages it with M206, appends a second edit and unstages the first with M207. M205 reports the literal path’s porcelain v1 status at each step. The candidate commands run with Git off PATH. Pinned Git creates the disposable history and supplies the reference operations using a separate index on the same working files.

The [contract](../../linkededit/specs/Lib.antt) and [kernel](../../linkededit/src/lib.rt) check a completed sequence of observations. The supplied working name must equal the requested path. M199 binds all three stage-zero records to that path. The staged ID must differ from the initial ID, and the restored ID must equal the initial one. Omitting validation of the final row leaves the return theorem open in the [negative control](negative.log).

The host supplies the observations and their order. The proof does not establish that filesystem operations occurred. The run trusts a stable private directory layout, complete listing and selection, process wiring, SHA-1, zlib and filesystem locking. It covers a tracked non-executable regular file with raw content, loose objects and a version 2 index. Git and the candidate share an object store. The test checks the new staged blob before Git runs its own add.

## Observed results

All five NUL-terminated status comparisons agreed with Git, including empty output on checkout and `MM` after the second edit. All 2,349 entries matched the alternate Git listing at checkout, add and restore. Unstaging recovered the initial index byte for byte while preserving both working edits. The primary and detached indexes stayed unchanged.

The checker refused a stale restored row, an unchanged middle ID and two mismatched paths. All 27 executables matched their verdicts. The log records 490 SHA-256 hashes.

Six upstream scripts recorded 242 passes and 16 skips.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow linkedpopulate linkedfiles bigstatus linkedstatus linkededit |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkededit/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkededit/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t7508-status.sh t2070-*sh t2072-*sh t1506-*sh t3700-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
