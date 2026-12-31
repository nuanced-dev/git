# M233 · Populate a linked worktree from an existing branch

[Walkthrough](demo.mp4) · [Test](../../linkedexisting/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedexisting/cli.py) runs `worktree add review verified-git` with Git off PATH. In this disposable layout review is a sibling of the primary directory named repo. The local branch verified-git points to the parent of main. Their experiments snapshots have different root trees and file counts, so a checkout from the primary HEAD would fail the comparison. Pinned Git prepares the history and runs the reference command with an absolute destination in a separate copy.

## Proof boundary

The [contract](../../linkedexisting/specs/Lib.antt) and [kernel](../../linkedexisting/src/lib.rt) check that the proposed and installed symbolic HEAD records name the requested branch. They use the same supplied loose ref line to check the commit and return the canonical root tree ID line. Removing the installed HEAD check failed the intended [proof goal](negative.log). The host registers the worktree via M225, checks the revision and root around M216 index installation and populates the working files through M230.

The host supplies records, checks branch availability, enumerates files, performs filesystem operations, hashes and decompresses objects and invokes the checked programs. The private layout assumes stable directories, no concurrent writers, no hooks, reflogs or filters, simple branch names, loose SHA-1 objects and refs, a version 2 index up to 1 MiB and ordinary 100644 files up to 64 MiB combined. Late failure can leave a partial checkout. The comparison covers staged paths, modes and IDs. Index stat fields and cache extensions can differ.

## Observed results

All 17 executables matched their verdicts byte for byte. The [first run](first.log) refused the valid checkout because the adapter supplied the raw ref line instead of the proposed symbolic HEAD. The corrected adapter passes the proposed symbolic HEAD before registration and reads back the installed HEAD afterward.

With Git off PATH, the corrected adapter checked out the parent snapshot. The attached HEAD, root tree and normalized worktree listing matched the independent Git checkout. All 2,336 stage entries matched. All 2,336 files matched by path, permission bits and content across 36,657,934 bytes. Git reported a clean diff using an index copy. Repeated attempts to check out the busy branch preserved both indexes, the working files and the primary HEAD and refs.

The test also rejected malformed refs, held locks, occupied destinations, symlinks and inconsistent HEAD, revision and digest inputs. The comparison log records 425 SHA-256 hashes. Four upstream scripts exercised pinned Git with 259 passes and two skips.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedexisting |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedexisting/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedexisting/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2400-*sh t2407-worktree-heads.sh t2005-checkout-index-symlinks.sh t2006-checkout-index-basic.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
