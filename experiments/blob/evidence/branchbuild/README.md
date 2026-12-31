# M106 · Rebuild the reviewed branch tip

A reviewer expects main. Another branch called review points at the same commit. Switching HEAD to review preserves both exports and the entire change report. This checker also checks which branch is attached.

## Proof and trust

With the declared scratch capacities, the [total checker](../../branchbuild/src/lib.rt) accepts exactly the [specified conjunction](../../branchbuild/specs/Lib.antt). [M104](../baselinebuild/README.md) checks the supplied baseline, sole parent, committed sources, two directed edits, report and both exports. [M105](../branchtip/README.md) checks that symbolic HEAD names the requested branch and its loose ref contains the very same child ID used in the source review.

The caller chooses a trustworthy baseline and branch name. The host reads HEAD and the branch file separately in a stable standalone SHA-1 repository. There is no atomic snapshot or protection against a concurrent checkout. The proof trusts supplied digests, object collection, file enumeration, I/O, packet handling, the specifications and toolchain. The host must preserve checked files through compilation. Fresh package labels share the existing Rattle workspace and dependencies.

The fixture covers M92's specific edit offsets, regular files up to two path components, at most 128 files, and supported loose bodies up to 9,999 bytes. Branch names match `[a-z][a-z0-9-]{0,62}`. Packed refs and detached builds are outside this profile.

## Evidence

The [optimized build](build.log) passed. Removing the branch check [failed the proof](negative.log). Six [upstream suites](upstream.log) passed 139 tests with two filesystem-specific skips on Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

The first [fixture run](fixture-failure.log) repeated recovery and tried to rename a second export onto an occupied directory. The [corrected test](../../branchbuild/test.py) removes the duplicated loop and runs in fresh disposable repositories.

The [corrected run](checked.log) matched 37 executables to their verdicts byte for byte. All 479 source and helper hashes matched, including 471 checked against the queued parent. Both object graphs matched Git (13 objects at the root and 19 at the child), strict fsck passed, and each recovered index and eight-file export matched Git.

Switching HEAD from main to review at the same child passed M104. M106 refused the pair when expecting main and accepted it when expecting review. Detached HEAD and a stale main failed. After restoring main, both fresh builds matched their verdicts. Each rejected 27 challenges including the opposite version. The two machine code sections differed. The [24-second recap](demo.mp4) presents the test results.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff byteedit manifestguard treesources commitsources commitreview commitedit parentedit parentbuild baselinebuild branchtip branchbuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/branchbuild/check.sh negative
docker exec "$box" bash /rt/rattle/branchbuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|byteedit|manifestguard|treesources|commitsources|commitreview|commitedit|parentedit|parentbuild|baselinebuild|branchtip|branchbuild)/' evidence/branchbuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh` in the test directory.
The [check script](../../branchbuild/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
