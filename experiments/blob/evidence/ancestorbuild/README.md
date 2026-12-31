# M125 · Pin both checker revisions before rebuilding

The [rehearsal](../../ancestorbuild/test.py) creates two versions of the eight-file M92 checker package in independent candidate and Git repositories. It damages a working file, adds an untracked file and discards each disposable index before recovering the parent and then the child. For each revision, Git supplies an expected commit ID and a second, different commit ID with the very same tree.

## Proof and trust

Given the declared buffer capacities, the [total checker](../../ancestorbuild/src/lib.rt) accepts exactly the [specified conjunction](../../ancestorbuild/specs/Lib.antt). The expected ID must equal the selected commit ID passed to [M124](../ancestorreceipt/README.md). That check connects the attached branch and first-parent history to the installed index bytes, committed files, expected source list and observed export.

The host calls the checker separately at depths 1 and 0 before moving each export. A separate [M113 review](../treebuild/README.md) checks the pair and the approved edits before compilation. The host supplies trusted expectations, reads files, inflates objects, computes digests and marshals packets. The proof assumes the specifications and toolchain. It does not cover filesystem operations, the handoff between invocations, compilation or authentication. The repository and build inputs must remain stable. Both fresh labels share the Rattle workspace and dependencies.

The supported profile uses short attached branches, first-parent depths 0 through 31, loose SHA-1 objects with bodies up to 9,999 bytes, a synthetic version 2 index and 1 to 128 regular files with at most two path components.

## Evidence

The [build](build.log) passed. Bypassing the selected commit comparison [failed the proof](negative.log). Nine [upstream suites](upstream.log) passed 163 tests with two filesystem-specific skips at Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

The [checked run](checked.log) matched 41 executables to their verdicts. All 566 local input hashes matched, including 558 checked against the queued parent. Git and the candidate agreed on all 13 root and 19 child objects. Strict fsck passed. The staged listings and eight exported files per revision matched Git.

Each revision rejected nine challenges, including the alternate commit with the same tree, then accepted the restored package. The separate history review accepted the original pair before compilation. Both fresh builds matched their verdicts, rejected 27 challenges each including the other version, and produced distinct machine code. The [24-second demo](demo.mp4) summarizes the checks.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff byteedit manifestguard treesources commitsources commitreview commitedit parentedit parentbuild baselinebuild branchtip branchbuild pinnedbuild commitmessage messagebuild commitidentity identitybuild indexabletree treebuild treeindex treeindexwrite treeinstall sourceinstall commitinstall branchinstall indexreceipt exportreceipt ancestorinstall ancestorreceipt ancestorbuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/ancestorbuild/check.sh negative
docker exec "$box" bash /rt/rattle/ancestorbuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|byteedit|manifestguard|treesources|commitsources|commitreview|commitedit|parentedit|parentbuild|baselinebuild|branchtip|branchbuild|pinnedbuild|commitmessage|messagebuild|commitidentity|identitybuild|indexabletree|treebuild|treeindex|treeindexwrite|treeinstall|sourceinstall|commitinstall|branchinstall|indexreceipt|exportreceipt|ancestorinstall|ancestorreceipt|ancestorbuild)/' evidence/ancestorbuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../ancestorbuild/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
