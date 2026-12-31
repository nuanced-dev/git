# M254 · Create a child from the paired tree and linked parent

[Walkthrough](demo.mp4) · [Test](../../linkedpaircommit/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedpaircommit/cli.py) combines a single M253 tree write with a single-parent commit-tree operation, with Git off PATH. Git prepares the two public experiments snapshots and initial indexes. M240 creates verified-git at the parent of main and M225 attaches review. M251 stages site/build.mjs and blob/recursivetree/main.rs from main over independent working drafts. The test copies the index and object store before the candidate writes. Pinned Git later runs write-tree and commit-tree on those copies.

## Proof boundary

The [contract](../../linkedpaircommit/specs/Lib.antt) and [kernel](../../linkedpaircommit/src/lib.rt) require a canonical tree line whose ID matches the supplied digest. M209 checks the parent against the supplied linked HEAD line and prepares the specified child body with the same tree. Omitting the digest comparison failed the intended [return proof](negative.log).

The host connects M253 to the commit kernel, reads the tree back and computes the SHA-1 of the framed bytes. Filesystem access, traversal coverage, hashing, compression, message handling and orchestration remain trusted. The adapter expects both named files, stable private siblings, regular 100644 entries, loose SHA-1 objects, a stage-zero v2 index and no concurrent writers. It uses a fixed test identity and timestamp, one UTF-8 message and one parent. Objects may remain unreferenced. The walkthrough presents log excerpts.

## Results

All 29 executables matched their verdicts. The log records 538 SHA-256 hashes. Against Git dec13ab65fd1479d0d70a320aeac692fd289dcf2, 97 upstream tests passed and six skipped for permission or filesystem prerequisites.

The candidate and Git independently produced the same 233-byte commit body and child ID `f9e4ae764ce0aa2244166c6fbb8fc7fb5db6bd6a`. The sole parent was `d87a3f9d5f165f80d7d828e4fe8e5a7102905765`. Both writers produced root `4908bb376885d20faf10e5dd8780b55a0fedd9ab` with identical recursive listings for 2,337 paths.

The child contained the staged 21,318-byte site source and 1,527-byte Rust source. Strict fsck passed and diff-tree reported exactly one modification and one addition. Both drafts, refs, linked metadata and indexes stayed unchanged. The adapter rejected a stale parent. Direct checks rejected malformed or mismatched root lines and inconsistent parent IDs.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock worktreeunlock newbranch linkednew lockedadd pastbranch linkedexisting linkedref linkedreftree linkedrefshow linkedrefrestore linkedrefcached linkedrefread linkedrefinsert linkedrefremove linkedrefpair linkedrefundo linkedwrite linkedstatus linkedpairtree linkedcommit linkedpaircommit |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedpaircommit/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedpaircommit/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t1100-*sh t3100-*sh t3700-*sh t1010-*sh t1012-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
