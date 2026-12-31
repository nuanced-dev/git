# M235 · List attached and detached worktrees

[Walkthrough](demo.mp4) · [Test](../../worktreelist/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../worktreelist/cli.py) runs `worktree list --porcelain -z` from the primary repository with Git off PATH. Pinned Git prepares a disposable repository from two public experiments snapshots. M225 registers review on the verified-git branch. M224 then registers prior at the parent commit with detached HEAD. Git and the candidate read the same absolute paths, including a space. The comparison uses the entire binary output without path substitution.

## Proof boundary

The [contract](../../worktreelist/specs/Lib.antt) and [kernel](../../worktreelist/src/lib.rt) specify and emit both forms of a record. Given adequate output space, success is equivalent to the M202 revision and HEAD checks. On success the output contains the supplied path, the decoded object ID, the full branch ref or detached marker and exactly the specified NUL separators. The adapter also checks the sibling links through M198 and M202 before returning any output.

The host supplies paths and files, enumerates the registry, orders siblings by path bytes after the primary and concatenates records. This assumes a stable private layout with a primary named repo, simple sibling and branch names, loose SHA-1 refs and valid commit objects. The command does not inspect object contents. It supports at most 128 worktrees including the primary, with paths up to 4,096 bytes subject to the link packet limits. Locked and missing worktrees, bare and unborn repositories, packed refs and arbitrary registry names are outside this profile.

## Verification

The [first mutation](first.log) changed both terminators and exposed an additional size check. After bounding both inputs, [changing only the attached record’s final NUL to LF](negative.log) failed the exact output proof alone. The two upstream scripts exercised pinned Git with 39 passes and no skips.

All five executables matched their verdicts. The log records 87 SHA-256 hashes. All five listings matched Git byte for byte. The three-record listing measured 348 bytes in this run. The primary came first, followed by prior and review in path order. Moving the verified-git branch to the parent changed the listing. Restoring it reproduced the original bytes.

The candidate refused locked or missing worktrees, crossed links and invalid HEAD records without printing partial results. The final primary HEAD, branch refs, index and sibling metadata matched their saved copies.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall linkedattach linkedcreate worktreelist |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/worktreelist/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/worktreelist/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2402-worktree-list.sh t2407-worktree-heads.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
