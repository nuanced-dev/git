# M234 · Commit a staged decoder edit from a full checkout

[Walkthrough](demo.mp4) · [Test](../../fullcycle/test.py) · [Comparison log](checked.log) · [Upstream scripts](upstream.log)

The [test](../../fullcycle/test.py) starts from a disposable repository that pinned Git prepared from two public experiments snapshots. M231 creates a branch and populates a linked checkout with Git off PATH. The test edits the decoder, stages it with M206 and makes another working edit. The [adapter](../../fullcycle/cli.py) checks the commit body before using M210’s branch update procedure. Git operates as a reference with a separate object directory and index, and checks the resulting ref in a separate bare repository.

## Proof boundary

The [contract](../../fullcycle/specs/Lib.antt) and [kernel](../../fullcycle/src/lib.rt) connect two checks. M203 resolves the supplied parent commit to the initial checkout tree. M209 requires that same revision as the parent when preparing the child from the staged tree. Success gives the exact child body for the supplied identity and finished message. The executable uses the fixed test identity, timestamp and message. The adapter compares both encodings before writing the commit.

The host supplies records, obtains the initial root, walks directories, selects paths, constructs batches, handles locking and filesystem changes, hashes and decompresses loose objects and calls the checked programs. This assumes a stable private layout with no concurrent writers, reflogs, hooks or filters, simple loose SHA-1 refs, a version 2 index up to 1 MiB and ordinary 100644 paths. The checkout accepts up to 64 MiB combined. A late failure may leave a partial checkout or unreferenced objects. The proof covers the supplied records. The end-to-end comparison tests their connection to the filesystem.

## Verification

The [first mutation](first.log) exposed an additional buffer precondition in the executable. After adding explicit size checks and scratch buffers, [removing the checkout root comparison](negative.log) failed only the intended return goal. All 43 executables matched their verdicts byte for byte.

The [initial comparison](interrupted.log) reached the tree build but ended without an exit status. The test-only rerun used the same 668 recorded input and output hashes. The six upstream scripts exercised pinned Git separately with 739 passes and 20 skips.

The rerun completed successfully. All 2,349 working files and modes matched Git before editing. The candidate and pinned Git agreed on the full staged listing at checkout, after staging and after committing. They returned identical status bytes at all five steps. The commit contained the 11,284-byte staged decoder. The 11,299-byte working copy retained the second edit, and the other 2,348 files stayed unchanged.

Git independently produced the same 219-byte commit body and ID `74110dcf52c5491e4d0a67ff8f1c8fe452c2bddd`. Strict fsck passed. Only the disposable linked branch advanced. The primary branch and both indexes were unchanged by the commit. The candidate refused a stale parent, a wrong branch and a held lock. The record checks rejected mismatched root, parent, revision, digest, path and body inputs.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach newbranch linkednew linkedfull linkedpopulate linkedfiles bigstatus linkedstatus linkedwrite linkedcommit bigadvance linkedadvance linkedcycle fullcycle |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/fullcycle/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/fullcycle/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2400-*sh t2407-worktree-heads.sh t1400-*sh t1100-*sh t3700-*sh t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
