# M126 · Check the copied files before and after compilation

The [rehearsal](../../buildinputs/test.py) recovers two eight-file M92 packages from a disposable history. After the separate M113 history review, the host restores each saved index and export, copies the export into a fresh build directory and checks the files there against the corresponding commit.

## Proof and trust

With the stated buffer capacities, the [total checker](../../buildinputs/src/lib.rt) accepts exactly the [specified conjunction](../../buildinputs/specs/Lib.antt). [M125](../ancestorbuild/README.md) verifies the pinned ancestor, attached branch, index, expected files and export. M46 compares the same committed source list with the ordered paths and contents observed in the build directory.

The [host](../../buildinputs/files.py) reads the package, export, index and refs again after verification. The fixture calls the checker before and after compilation. Those observations cannot establish that files stayed unchanged between reads or prove which files the compiler consumed. Stability, file enumeration, packet handling, inflation, digests, expected IDs and source manifests remain trusted. The proof assumes the specifications and toolchain. The builds share a workspace and dependencies outside the package.

The profile covers 1 to 128 regular files, paths of at most two components, loose SHA-1 objects with bodies up to 9,999 bytes, first-parent depths 0 through 31, short attached branches and synthetic version 2 indexes. The package comparison covers paths and bytes. Empty directories and filesystem metadata are outside that comparison.

## Evidence

The [build](build.log) passed. Bypassing the package comparison [failed the proof](negative.log). Nine [upstream suites](upstream.log) passed 163 tests with two filesystem-specific skips on Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

The [checked run](checked.log) matched all 42 executable copies to their verdicts. All 572 local input hashes matched, including 564 checked against the queued parent. Git and the candidate agreed on 13 root and 19 child objects. Strict fsck passed. Both staged listings and all eight exported files in each revision matched Git.

For each copied package the checker refused a changed implementation, the other version's implementation and spec together, an extra file and a missing proof. All eight restored files matched the pinned sources before and after each build. Both rebuilt executables matched their verdicts, rejected 27 challenges each and had distinct machine code. The [24-second demo](demo.mp4) recaps the tests.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff byteedit manifestguard treesources commitsources commitreview commitedit parentedit parentbuild baselinebuild branchtip branchbuild pinnedbuild commitmessage messagebuild commitidentity identitybuild indexabletree treebuild treeindex treeindexwrite treeinstall sourceinstall commitinstall branchinstall indexreceipt exportreceipt ancestorinstall ancestorreceipt ancestorbuild buildinputs |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/buildinputs/check.sh negative
docker exec "$box" bash /rt/rattle/buildinputs/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|byteedit|manifestguard|treesources|commitsources|commitreview|commitedit|parentedit|parentbuild|baselinebuild|branchtip|branchbuild|pinnedbuild|commitmessage|messagebuild|commitidentity|identitybuild|indexabletree|treebuild|treeindex|treeindexwrite|treeinstall|sourceinstall|commitinstall|branchinstall|indexreceipt|exportreceipt|ancestorinstall|ancestorreceipt|ancestorbuild|buildinputs)/' evidence/buildinputs/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../buildinputs/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
