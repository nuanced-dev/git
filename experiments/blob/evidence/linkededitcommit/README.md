# M261 · Create a child of the attached branch from two staged edits

[Walkthrough](demo.mp4) · [Test](../../linkededitcommit/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

Git prepares disposable linked worktrees from two public experiments snapshots. M258 stages edits to site/build.mjs and blob/recursivetree/main.rs. The harness edits both files again. The [adapter](../../linkededitcommit/cli.py) checks the named branch and expected parent, calls M260 once and creates a single-parent commit without updating a ref. Candidate commands run with Git off PATH. Git independently runs write-tree and commit-tree using copies of the index and object store taken before the candidate writes. M257 reports two-file status. The walkthrough presents log excerpts.

## Proof boundary

The [contract](../../linkededitcommit/specs/Lib.antt) and [kernel](../../linkededitcommit/src/lib.rt) require the symbolic HEAD to name the supplied branch. The same canonical reference line provides the parent for M254. The tree line must match the supplied root digest. Success yields the specified child body for the supplied identity and finished message. Dropping the attachment check failed the intended [return proof](negative.log).

The host connects paths to observations, reads refs, supplies hashes, compresses and installs objects, and orchestrates the checks. The wrapper uses a fixed identity and timestamp, one UTF-8 message, a 10,000-byte message buffer and 9,999 bytes for the bounded commit body. This run assumes stable private siblings, loose SHA-1 refs and objects, a stage-zero v2 index, regular non-executable files, no concurrent writers and no filters. M260 requires later drafts for the two named files. The new child remains unreferenced.

## Results

Git independently reproduced all 236 commit bytes and child ID `d388c2dab11edfedbb797740c88e3fb46120ca86`. Its parent was `9f9b02ea22ce1267ae8fa3bc24392dd60de1ec46` and its 2,349-path tree was `052f11adc048814cb8fc84f1a6b0e38b7aadb22a`. Strict fsck passed. The two modifications contained 21,334 staged site bytes and 1,543 staged Rust bytes. Both paths still showed `MM`. Both drafts, all refs and three indexes were unchanged.

The adapter refused a stale parent, wrong branch and detached HEAD. The executable rejected inconsistent symbolic HEAD, branch, revision, tree and parent inputs. All 26 executables matched their verdicts. The run recorded 503 SHA-256 hashes. Against Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`, 218 upstream tests passed and 16 skipped.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath linkedshow bigstatus linkedstatus linkedpairstatus linkedpairadd statfile linkedattach linkedwrite linkedpairtree linkededittree linkedcommit linkedpaircommit linkededitcommit |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkededitcommit/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkededitcommit/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t1100-*sh t3100-*sh t3700-*sh t1010-*sh t1012-*sh t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```
