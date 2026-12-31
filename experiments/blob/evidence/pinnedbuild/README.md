# M107 · Check the expected parent commit

Identical source trees can belong to different histories. The [fixture](../../pinnedbuild/test.py) saves the initial commit ID before creating the child. It later changes the root message and recreates the child with that new parent. Both trees, both exports, the branch name and the modification report stay the same.

## Proof and trust

With the declared scratch capacities, the [total checker](../../pinnedbuild/src/lib.rt) accepts exactly the [specified relation](../../pinnedbuild/specs/Lib.antt). It applies [M106](../branchbuild/README.md) to both commits and requires the parent ID used in that check to equal the caller's expected ID byte for byte. M106 checks the sole parent link, the attached branch tip, the baseline sources, the two directed version edits, their report and both exports.

The caller must get the parent ID independently of the history under review. This check does not authenticate the caller or constrain the child's message. The host supplies digests, reference files and source listings. The proof trusts hashing, compression, packet handling, I/O, the specifications and toolchain. Files must remain stable from inspection through compilation. Both fresh package labels share the Rattle workspace.

This rehearsal covers M92's specific edit offsets, regular files with at most two path components, up to 128 files, supported loose SHA-1 object bodies of at most 9,999 bytes and a short branch name matching `[a-z][a-z0-9-]{0,62}`.

## Evidence

The [optimized build](build.log) passed. Removing the parent comparison [failed the proof](negative.log). Six [upstream suites](upstream.log) passed 139 tests with two filesystem-specific skips on Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

The [checked run](checked.log) matched 37 executables to their verdicts byte for byte. All 484 local input hashes matched, including 476 verified against the queued parent. The root and child graphs matched Git at 13 and 19 objects respectively. Strict fsck passed. Both recovered indexes and all eight exported files per revision matched Git.

M106 accepted the alternate history. M107 refused it with the original parent ID and accepted it with the alternate ID. After restoring the original history, five incorrect IDs failed. Both fresh builds matched their verdicts and rejected 27 challenges each, including the other version. Their machine code differed. The [24-second demo](demo.mp4) summarizes the experiment.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff byteedit manifestguard treesources commitsources commitreview commitedit parentedit parentbuild baselinebuild branchtip branchbuild pinnedbuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/pinnedbuild/check.sh negative
docker exec "$box" bash /rt/rattle/pinnedbuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|byteedit|manifestguard|treesources|commitsources|commitreview|commitedit|parentedit|parentbuild|baselinebuild|branchtip|branchbuild|pinnedbuild)/' evidence/pinnedbuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh` in the test directory.
The [check script](../../pinnedbuild/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
