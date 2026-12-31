# M221 · Commit the staged decoder and keep the next edit in the working file

[Walkthrough](demo.mp4) · [Build and comparisons](checked.log) · [Test](../../linkedcycle/test.py) · [Upstream tests](upstream.log)

The disposable review worktree starts without a private index. M216 reads the tip tree, M218 selects the decoder package and M217 checks it out. The test edits `blob/trees/src/lib.rt`, stages it with M206 and appends a second edit. M199 reads the staged blob. M210 creates a child and advances the attached review branch. M204 reads the new committed file. M205 reports literal path status throughout. Candidate commands run with Git off PATH.

Pinned Git creates the disposable history and worktree layout. The reference add, write-tree and commit-tree use a separate index and a copy of the loose object store made before staging. Git also checks the ref update in a separate bare repository. The test uses a fixed identity, timestamp and one-line message.

The [contract](../../linkedcycle/specs/Lib.antt) and [kernel](../../linkedcycle/src/lib.rt) require distinct initial and staged IDs and validate both stage-zero rows for the same path. The supplied committed body must equal the staged bytes and differ from the later working bytes. Removing the staged-body comparison leaves the return theorem open in the [negative control](negative.log).

The proof concerns the supplied records and bodies. The host connects observations to the files, IDs and operations and supplies their order. The run trusts private stable directories, complete enumeration, process wiring, filesystem locks, SHA-1, zlib and the toolchain. This profile uses regular files, a version 2 index, loose SHA-1 objects and a single attached branch without reflogs. It does not cover concurrent writers or crash recovery.

## Observed results

The checked checkout populated 14 files. The decoder grew from 11,268 to 11,284 bytes when staged, then to 11,299 bytes in the working file. The committed decoder matched all 11,284 staged bytes. The second edit stayed unstaged. All five status observations and all three 2,349-entry stage listings matched Git.

Git independently produced the same 219-byte commit `74110dcf52c5491e4d0a67ff8f1c8fe452c2bddd`. Only the decoder changed. Strict fsck passed. The primary branch, detached HEAD and all three indexes stayed unchanged during the commit. The test refused a stale parent, wrong branch, detached HEAD, held lock, wrong body, missing divergence, stale row and wrong path.

All 36 executables matched their verdicts. The log records 601 SHA-256 hashes. Five upstream scripts recorded 502 passes and 20 skips.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow linkedpopulate linkedfiles bigstatus linkedstatus linkedwrite linkedcommit bigadvance linkedadvance linkedcycle |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedcycle/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedcycle/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t1400-*sh t1100-*sh t3700-*sh t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
