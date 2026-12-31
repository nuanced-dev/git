# M111 · Check both recorded identities before rebuilding

The [fixture](../../identitybuild/test.py) creates four alternate children in a disposable repository. It changes the name or time zone in one role at a time. Git returns the exact original body with just that value replaced. The parent, tree, timestamps and message remain fixed.

## Proof and trust

Given the declared scratch capacities, the [total checker](../../identitybuild/src/lib.rt) accepts exactly the [specified conjunction](../../identitybuild/specs/Lib.antt). [M109](../messagebuild/README.md) checks the expected parent, attached branch, source baseline, directed edits, change report, exports and child message. [M110](../commitidentity/README.md) compares both identity fields in order using the same child ID, fanout path, supplied digest and inflated commit frame.

The caller supplies the expected values. Comparing recorded attribution cannot authenticate the author or committer. The host computes digests and reads files. The proof trusts those observations, packet handling, specifications and toolchain. Files must remain stable through compilation. The fresh package labels share one Rattle workspace and its dependencies.

This rehearsal covers M92's two edit offsets, up to 128 regular files with at most two path components, a canonical attached short branch and supported loose SHA-1 bodies up to 9,999 bytes. Each identity field contains 1–255 bytes without NUL or LF.

## Evidence

The [optimized build](build.log) passed. Skipping both identity checks [failed the proof](negative.log). Eight [upstream suites](upstream.log) passed 149 tests with two filesystem-specific skips on Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

The [checked run](checked.log) matched 37 executables to their verdicts byte for byte. All 502 local input hashes matched, including 494 verified against the queued parent. Git and the candidate agreed on the 13 objects at the root and 19 at the child. Strict fsck passed. Both recovered indexes and all eight exported files per revision matched Git.

M109 accepted all four altered commits. M111 refused each with the original expectations, accepted each with the exact replacement values and refused all four role swaps. After restoring the original child, both fresh builds matched their verdicts and rejected 27 challenges each, including the other version. Their machine code differed. The [24-second recap](demo.mp4) shows the results.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff byteedit manifestguard treesources commitsources commitreview commitedit parentedit parentbuild baselinebuild branchtip branchbuild pinnedbuild commitmessage messagebuild commitidentity identitybuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/identitybuild/check.sh negative
docker exec "$box" bash /rt/rattle/identitybuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|byteedit|manifestguard|treesources|commitsources|commitreview|commitedit|parentedit|parentbuild|baselinebuild|branchtip|branchbuild|pinnedbuild|commitmessage|messagebuild|commitidentity|identitybuild)/' evidence/identitybuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t7518-ident-corner-cases.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1100-commit-tree-options.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh` in the test directory.
The [check script](../../identitybuild/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
