# M231 · Create a branch and populate its worktree in one command

[Walkthrough](demo.mp4) · [Test](../../linkedfull/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedfull/cli.py) runs `worktree add -b verified-git review HEAD` with Git off PATH. Here the simple name review designates a sibling of the primary directory named repo. Pinned Git prepares two disposable copies of the public experiments history. The reference command uses the absolute destination in the other copy. The candidate registers the new branch and sibling through M228, populates the private index through M216 and checks out every regular file through M230.

## Proof boundary

The [contract](../../linkedfull/specs/Lib.antt) and [kernel](../../linkedfull/src/lib.rt) bind the primary HEAD, source ref, new branch ref and installed symbolic HEAD to the commit supplying the checkout root. The kernel returns the canonical tree ID line on acceptance. Dropping the sibling HEAD check broke the intended [return goal](negative.log). The host checks that the history lookup returns the same revision and tree before and after index creation.

The host supplies the records, enumerates paths, handles filesystem access and locks, hashes and decompresses objects and calls the checked executables. The private layout assumes stable directories, no concurrent writers, no hooks, reflogs or filters, simple branch names, valid loose SHA-1 objects and refs, a version 2 index up to 1 MiB and ordinary 100644 files up to 64 MiB combined. A failure after registration can leave a branch or partial worktree. The comparison covers staged names, modes and IDs. Index stat data and cache extensions can differ.

## Observed results

All 19 executables matched their verdicts byte for byte. The comparison log records 443 SHA-256 hashes.

The [first upstream run](upstream-first.log) failed t2400 case 153, which checks quiet worktree creation from a valid HEAD. Its cause remains unknown. On a [fresh test root with verbose logging](upstream.log), the same case passed. The four pinned Git scripts recorded 259 passes and two skips for filesystem prerequisites. These scripts exercise Git itself. The separate differential test runs the candidate against an independent copy.

With Git off PATH, the candidate created the branch, linked index and working files. The branch refs, root tree and worktree listing matched the Git copy after normalizing the temporary roots. All 2,349 staged entries matched. All 2,349 working files matched by path, permission bits and contents across 36,863,141 bytes. Git reported a clean checkout with `diff --quiet` on an index copy.

The candidate refused existing destinations, held locks and malformed inputs. Repeated creation attempts preserved the working files, primary HEAD, main branch and both indexes. The kernel rejected a mismatched sibling HEAD, revision, digest and destination.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkednew newbranch linkedattach linkedfull |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedfull/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedfull/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2400-*sh t2407-worktree-heads.sh t2005-checkout-index-symlinks.sh t2006-checkout-index-basic.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
