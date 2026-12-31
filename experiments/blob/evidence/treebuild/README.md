# M113 · Check both revisions for empty directories

The [fixture](../../treebuild/test.py) adds an empty directory to the child, the parent or both. Each case uses the corresponding parent ID and moves the disposable main branch to the new child. This keeps the branch and parent checks satisfied while testing what the exported files leave out.

## Proof and trust

With the declared scratch capacities, the [total checker](../../treebuild/src/lib.rt) accepts exactly the [specified conjunction](../../treebuild/specs/Lib.antt). [M111](../identitybuild/README.md) checks both committed snapshots, their exports, the approved edits and the expected branch and commit data. [M112](../indexabletree/README.md) requires a nonempty listing for every directory in the same two verified snapshots. Each child entry is a regular file in this profile. Git permits empty child trees, but a file-only export loses them.

The caller chooses the baseline, parent ID, branch, message and identity values. The proof trusts frame digests, host observations, packet handling, specifications and toolchain. Recorded attribution cannot authenticate either person. Files must stay stable through compilation. The fresh package labels share a Rattle workspace and dependencies.

The scope remains M92's two edit offsets, at most 128 regular files with up to two path components, canonical attached short branches and supported loose SHA-1 object bodies up to 9,999 bytes.

## Evidence

The [optimized build](build.log) passed. Skipping the child revision's directory check [failed the proof](negative.log). Eleven [upstream suites](upstream.log) passed 239 tests with two filesystem-specific skips on Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

The [checked run](checked.log) matched 37 executables to their verdicts byte for byte. All 512 local input hashes matched, including 504 verified against the queued parent. The candidate and Git agreed on 13 objects at the root and 19 at the child. Strict fsck passed. Each recovered index and all eight exported files per revision matched Git.

Git returned the same recursive file lists and modification report for all three altered pairs. M111 accepted all three. M113 refused each, then accepted the restored original pair. Both fresh builds matched their verdicts and rejected 27 challenges each, including the other version. Their machine code differed. The [24-second recap](demo.mp4) shows the results.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff byteedit manifestguard treesources commitsources commitreview commitedit parentedit parentbuild baselinebuild branchtip branchbuild pinnedbuild commitmessage messagebuild commitidentity identitybuild indexabletree treebuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/treebuild/check.sh negative
docker exec "$box" bash /rt/rattle/treebuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|byteedit|manifestguard|treesources|commitsources|commitreview|commitedit|parentedit|parentbuild|baselinebuild|branchtip|branchbuild|pinnedbuild|commitmessage|messagebuild|commitidentity|identitybuild|indexabletree|treebuild)/' evidence/treebuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t7518-ident-corner-cases.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1100-commit-tree-options.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh` in the test directory.
The [check script](../../treebuild/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
