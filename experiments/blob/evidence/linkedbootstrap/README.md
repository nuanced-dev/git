# M223 · Rebuild both tree tools from the freshly committed decoder package

[Walkthrough](demo.mp4) · [Build and comparisons](checked.log) · [Test](../../linkedbootstrap/test.py) · [Upstream tests](upstream.log)

The test repeats [M222](../linkedrecheckout/README.md) with a snapshot of the public experiments subtree. It saves the review listing after staging a decoder comment, before adding a second working edit. The checked commands create a child commit from the staged tree. Git prepares a new detached sibling with no index or working files. Checked commands populate the package there. The build copies that sibling’s working files into a fresh directory for both targets.

The [contract](../../linkedbootstrap/specs/Lib.antt) and [kernel](../../linkedbootstrap/src/lib.rt) compare the supplied package records in order. Each original ID and complete stage row must equal its counterpart in the sibling. [M219](../linkedrebuild/README.md) checks the sibling rows against the NUL-terminated requests and the working manifest. Stripping exactly `blob/trees/` must give the build paths with all contents intact.

The [initial control](initial.log) stopped on a reserved name in the specification. After renaming it, removing the original row comparison left only the intended [open return goal](negative.log).

The proof checks supplied lists. The host supplies complete enumeration, observations in order, process wiring, copying and stable private paths. Blob checks are separate from the manifest theorem. The run trusts filesystem locking, SHA-1, zlib, Rattle and the build toolchain. Git prepares the disposable history and worktree layout and independently constructs the comparison commit in a separate object store. The profile uses regular files, loose objects, version 2 indexes and no reflogs. This rebuild covers the tree codec. Git still creates the worktree metadata.

## Observed results

The fresh checkout of child `74110dcf52c5491e4d0a67ff8f1c8fe452c2bddd` matched Git across 2,349 stage entries and 14 package files totaling 46,251 bytes. All 14 original package records matched. Stale, changed, reordered or missing records failed validation. The build manifest matched before and after compilation. The checkout, four indexes and later working edit stayed intact.

All 38 pipeline executables and the two freshly built tools matched their verdicts. The rebuilt tools reproduced all four package trees byte for byte. Both recovered suites passed, including 132 ordered pairs, 1,728 triples, 55 Git tree round trips and 90 rejections with empty output. The log records 642 SHA-256 hashes. Nine upstream scripts recorded 561 passes and 26 skips.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow linkedpopulate linkedfiles bigstatus linkedstatus linkedwrite linkedcommit bigadvance linkedadvance linkedcycle linkedrecheckout dirbuild linkedrebuild linkedbootstrap |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedbootstrap/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedbootstrap/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t2005-*sh t2006-*sh t1400-*sh t1100-*sh t3700-*sh t7508-status.sh t1010-*sh t1007-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
