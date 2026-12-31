# M239 · Check out all files on a new locked branch

[Walkthrough](demo.mp4) · [Test](../../lockedfull/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../lockedfull/cli.py) runs `worktree add --lock --reason "hold for review" -b verified-git review HEAD` with Git off PATH. It uses M238 for registration, M216 to install the index and M230 to populate the sibling. The test runs pinned Git in an independent copy of the disposable experiments history. It normalizes temporary path prefixes across repositories and compares the binary listing directly within the candidate repository. Git checks for differences using a copy of the index.

## Proof boundary

The [contract](../../lockedfull/specs/Lib.antt) and [kernel](../../lockedfull/src/lib.rt) require both the M238 registration and lock checks and M203 commit decoding for the same proposed revision. Success yields the exact root tree line. Bypassing the registration check failed the [return proof](negative.log).

The host supplies metadata, reads objects, computes SHA-1, inflates data, traverses trees and performs filesystem writes. It rechecks the marker and resolved root after index installation and checkout. This assumes a stable private layout, simple sibling and branch names, an attached primary, loose SHA-1 refs and objects, regular files, and no concurrent writers, hooks, filters or reflogs. There is no atomic rollback across these operations. A late error can leave a branch and a partially populated worktree.

## Results

All 23 executables matched their verdicts. The comparison log records 478 SHA-256 hashes. The independent checkout matched all 2,349 staged entries and 2,349 files, including 36,863,141 bytes and permission bits. Git reported a clean diff. The 16-byte lock marker survived checkout. Both worktree records matched Git before and after unlock.

The candidate refused changed lock data, crossed HEADs, an incorrect digest and an occupied destination. Repeated creation attempts left the original HEAD, main branch and both indexes intact.

The six upstream scripts ran against Git dec13ab65fd1479d0d70a320aeac692fd289dcf2. Of 321 cases, 319 passed and two skipped because the filesystem lacked case folding and Unicode normalization. The walkthrough presents excerpts from the comparison and negative proof logs.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist worktreelock worktreeunlock newbranch linkednew lockedadd lockedfull |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/lockedfull/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/lockedfull/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2400-worktree-add.sh t2402-worktree-list.sh t2403-worktree-move.sh t2407-worktree-heads.sh t2005-checkout-index-symlinks.sh t2006-checkout-index-basic.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
