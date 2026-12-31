# M259 · Unstage two tracked edits and keep both working drafts

[Walkthrough](demo.mp4) · [Test](../../linkedpairrestore/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedpairrestore/cli.py) restores two tracked entries in a linked worktree from HEAD under one index lock.

```sh
git --literal-pathspecs restore --staged -- site/build.mjs blob/recursivetree/main.rs
```

Git prepares disposable worktrees from two public experiments snapshots. M258 stages both edits. The harness edits both files again so each working draft differs from the index and HEAD. Candidate commands run with Git off PATH. The comparison uses Git restore on an alternate index, checks the header and raw entry bytes excluding extensions and checksum, compares complete stage listings and reads the working files. M257 reports the two status columns. The walkthrough shows log excerpts with escaped NUL delimiters.

## Proof boundary

The [contract](../../linkedpairrestore/specs/Lib.antt) and [kernel](../../linkedpairrestore/src/lib.rt) bind two literal requests to one canonical tree line, decode the supplied blob IDs and check ordered replacements through the same intermediate batch. Each batch has at most 128 entries. Removing the second request check failed the intended [return proof](negative.log).

The host connects path resolution to the supplied IDs, checks both paths occur, covers all batches, hashes bytes and handles filesystem operations. It rechecks the root, index and lock before replacing the index. The proof does not cover crashes or concurrent writers. This profile assumes stable private siblings, a stage-zero SHA-1 v2 index, loose objects, regular non-executable files tracked in both HEAD and the index and no filters. It excludes insertion and deletion.

## Results

All 2,349 entry records matched Git after unstaging and again with the path arguments reversed. The two restored index entries referred to 22,845 bytes of HEAD content. Both files went from `MM` to ` M` and the staged diff was empty. Both later drafts and the primary and sibling indexes were unchanged.

A held lock, absent second entry and duplicate path left the index unchanged. The executable rejected inconsistent roots, requests, IDs and intermediate records. All 19 executables matched their verdicts. The log records 421 SHA-256 hashes. Against Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`, 190 upstream tests passed and ten skipped.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath linkedshow bigstatus linkedstatus linkedpairstatus linkedpairadd statfile linkedpairrestore |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedpairrestore/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedpairrestore/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t2070-*sh t2072-*sh t1506-*sh t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
