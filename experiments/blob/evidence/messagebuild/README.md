# M109 · Check the full child message before rebuilding

The [fixture](../../messagebuild/test.py) creates a second child with the same subject line and an extra paragraph. Git checks that every header byte stays identical, including the tree and parent IDs. The branch moves to that new child in a disposable repository.

## Proof and trust

Given the declared scratch capacities, the [total checker](../../messagebuild/src/lib.rt) accepts exactly the [specified conjunction](../../messagebuild/specs/Lib.antt). [M107](../pinnedbuild/README.md) checks the expected parent, branch, source baseline, approved edits, change report and both exports. [M108](../commitmessage/README.md) compares the full message using the same child ID, fanout path, supplied digest and inflated commit frame.

The caller chooses the expected message, branch, parent ID and baseline. Message equality does not establish authorship or the truth of the text. The proof trusts host digest computation, filesystem observations, packet handling, specifications and toolchain. The files must remain stable through compilation. Both fresh labels use the existing Rattle workspace and dependencies.

The rehearsal covers the two M92 edit offsets, up to 128 regular files with at most two path components, a canonical attached short branch and supported loose SHA-1 object bodies up to 9,999 bytes. The message may be empty and must contain no NUL.

## Evidence

The [optimized build](build.log) passed. Removing the message comparison [failed the proof](negative.log). Seven [upstream suites](upstream.log) passed 144 tests with two filesystem-specific skips on Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

The [checked run](checked.log) matched 37 executables to their verdicts byte for byte. All 493 local input hashes matched, including 485 verified against the queued parent. The candidate and Git agreed on 13 objects at the root and 19 at the child. Strict fsck passed. Both recovered indexes and all eight exported files per revision matched Git.

M107 accepted the child with an extra paragraph. M109 refused it with the original expected message and accepted it with the full replacement text. After restoring the original child, five message mismatches failed. Both fresh builds matched their verdicts and rejected 27 challenges each, including the other version. Their machine code differed. The [24-second recap](demo.mp4) shows the results.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff byteedit manifestguard treesources commitsources commitreview commitedit parentedit parentbuild baselinebuild branchtip branchbuild pinnedbuild commitmessage messagebuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/messagebuild/check.sh negative
docker exec "$box" bash /rt/rattle/messagebuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|byteedit|manifestguard|treesources|commitsources|commitreview|commitedit|parentedit|parentbuild|baselinebuild|branchtip|branchbuild|pinnedbuild|commitmessage|messagebuild)/' evidence/messagebuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1100-commit-tree-options.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh` in the test directory.
The [check script](../../messagebuild/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
