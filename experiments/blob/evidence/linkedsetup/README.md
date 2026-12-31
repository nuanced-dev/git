# M226 · Register two worktrees and stage and restore a decoder edit

[Walkthrough](demo.mp4) · [Test](../../linkedsetup/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The candidate now registers both worktrees before running the M220 editing workflow. M225 attaches the existing verified-git branch at the tip. M224 registers a detached sibling at the parent. M216 creates both missing indexes. M218 selects the decoder package and M217 checks out those files in the attached directory. M205 reports status around M206 staging and M207 unstaging.

Git prepares the primary repository, public experiments snapshots, initial refs and primary index. Candidate commands run with Git off PATH. Pinned Git independently prepares alternate indexes for comparison and reads back staged content. The attached checkout contains only the selected package. Status covers the decoder source path.

## Proof boundary

The [specification](../../linkedsetup/specs/Lib.antt) requires a symbolic HEAD naming the requested branch with a canonical supplied ref, a detached HEAD matching its supplied revision and distinct revision lines. Distinctness is specific to this editing scenario. Git allows multiple worktrees at the same commit. The [kernel](../../linkedsetup/src/lib.rt) checks those conditions via M202. The host supplies the records and establishes parentage. M220 separately checks the original, added and restored rows for the same working path.

The [first control](first.log) also exposed a missing equality proof. After applying the byte equality lemma, dropping the distinctness check left only the intended [return goal](negative.log) open. All 30 executables matched their full verdicts. The log records 518 SHA-256 hashes.

The host still handles filesystem discovery, branch availability, locking, process wiring, hashing and compression. The run assumes private stable sibling directories, no concurrent writers or reflogs, simple names, loose SHA-1 objects and refs, version 2 indexes and regular files without filters. Registration can leave partial metadata on I/O failure.

## Observed results

The detached listing matched all 2,336 parent entries. All 2,349 attached entries matched Git before staging, after staging and after restoring. Five porcelain comparisons matched, including simultaneous staged and unstaged edits. The final index equaled the initial bytes, both working edits survived and the primary and detached indexes remained unchanged. The upstream Git run recorded 242 passes and 16 skips.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow linkedpopulate linkedfiles bigstatus linkedstatus linkededit linkedcreate linkedattach linkedsetup |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedsetup/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedsetup/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t7508-status.sh t2070-*sh t2072-*sh t1506-*sh t3700-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
