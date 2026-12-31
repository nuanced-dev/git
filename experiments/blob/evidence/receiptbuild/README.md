# M122 · Check the recovered package before rebuilding

The [rehearsal](../../receiptbuild/test.py) commits two versions of the M92 checker, damages a working file and removes the disposable indexes. The parent uses M73 recovery. The child uses M119 to create a fresh index from the attached main branch. M68 exports both revisions. Before either build, M122 checks the child and a separate [M113 review](../treebuild/README.md) checks the pair.

## Proof and trust

Given the declared scratch space, the [checker](../../receiptbuild/src/lib.rt) accepts exactly the [specified conjunction](../../receiptbuild/specs/Lib.antt). [M121](../exportreceipt/README.md) checks the branch, loose commit, two-level tree, blob contents, synthetic index bytes and exported file list. M46 compares the same committed source list to the caller's complete ordered package manifest. Editing both the export and expected list leaves the committed bytes as a third comparison.

The fixture derives expectations from the eight original package files before recovery. The caller must supply trustworthy expectations. The host reads files, inflates objects, computes digests, marshals packets and keeps the repository and build inputs stable. The proof assumes the specifications and toolchain. Filesystem operations, compilation and the handoff between separate executables remain outside the theorem. The two fresh labels share a workspace and dependencies.

The profile covers nonempty packages of up to 128 regular files, at most two path components, loose SHA-1 objects with bodies up to 9,999 bytes and a canonical attached short branch. The installed version 2 index must match the synthetic encoding before Git adds extensions.

## Evidence

The [build](build.log) passed. Removing the expected manifest comparison [failed the proof](negative.log). Nine [upstream suites](upstream.log) passed 163 tests with two filesystem-specific skips at Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

The [checked run](checked.log) matched 40 executables to their verdicts. All 555 local input hashes matched, including 548 checked against the queued parent. The candidate and Git agreed on all 13 root and 19 child objects. Strict fsck passed. Both staged listings and both eight-file exports matched Git.

The child check rejected nine altered inputs, including a coordinated change to the expected list and export, a damaged index and a stale commit. The separate history review accepted the restored pair. Both fresh builds matched their verdicts and rejected 27 challenges each, including the other version. Their machine code differed. The [24-second demo](demo.mp4) summarizes the checks.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff byteedit manifestguard treesources commitsources commitreview commitedit parentedit parentbuild baselinebuild branchtip branchbuild pinnedbuild commitmessage messagebuild commitidentity identitybuild indexabletree treebuild treeindex treeindexwrite treeinstall sourceinstall commitinstall branchinstall indexreceipt exportreceipt receiptbuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/receiptbuild/check.sh negative
docker exec "$box" bash /rt/rattle/receiptbuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|byteedit|manifestguard|treesources|commitsources|commitreview|commitedit|parentedit|parentbuild|baselinebuild|branchtip|branchbuild|pinnedbuild|commitmessage|messagebuild|commitidentity|identitybuild|indexabletree|treebuild|treeindex|treeindexwrite|treeinstall|sourceinstall|commitinstall|branchinstall|indexreceipt|exportreceipt|receiptbuild)/' evidence/receiptbuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../receiptbuild/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
