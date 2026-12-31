# M132 · Rebuild the single-file checkout helper

[M131](../encoderbuild/README.md) used a shared executable to prepare each output path and body. The [fixture](../../helperbuild/test.py) commits that helper, the index encoder, installer and checkout packages separately. It compares all reachable objects with pinned Git, damages a working file and removes the index in each fixture. The original tools recover all four packages for fresh builds.

The host records each first-generation replay directory immediately after copying its files and before adding the candidate and extracted code. It compares that list with the baseline before running the tools. During the second recovery the fixture removes the single-file helper from the temporary tool directory and requires checkout to fail before creating the output directory. It links the freshly built helper into that location and checks the inode before retrying. The recovered checkout adapter still imports the original Python module for file preparation.

## Proof and trust

Under the declared buffer bounds the [checker](../../helperbuild/src/lib.rt) accepts exactly the [specified conjunction](../../helperbuild/specs/Lib.antt). M131 checks the pinned sources, independent Git export, both candidate exports, both build directories, two branch observations and both indexes. M46 checks the recorded first replay directory against the same committed sources when the second export is available.

The [host](../../helperbuild/files.py) supplies expectations, digests, object frames and filesystem observations. It establishes which files and executables the test uses. The proof assumes the specifications and toolchain. The observations require stable private repositories and cannot detect transient changes. Both generations share the Rattle workspace, object readers and index lookup. Executable comparisons and recovered tests are empirical.

The profile covers short attached branches, loose SHA-1 object bodies up to 9,999 bytes, 1 to 128 regular files with at most two path components and synthetic version 2 indexes without extensions. File comparisons exclude empty directories and metadata.

## Evidence

The [build](build.log) passed. Bypassing the replay source comparison [failed the proof](negative.log).

The [run](checked.log) matched 46 executables and eight fresh builds to their verdicts. All four object graphs matched Git with 14, 13, 13 and 14 objects. Removing the encoder left no index or lock. Removing the file helper left no output directory. With both tools restored, every index matched the first generation and all exports matched Git. Each fixture rejected swapped, incomplete and edited replay sources. All four recovered suites passed. We checked 607 source hashes including 599 against the previous public tree.

Nine [upstream suites](upstream.log) passed 163 tests with two filesystem-specific skips on Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

Each pair of extracted `.text` sections matched. The [ELF comparison](compare.log) found 16 differing bytes per executable, eight in the GNU build ID and eight in read-only data containing the generated source path. Full binaries differed. To repeat the comparison, save the positive check script's combined output as `checked.log` in the container and run [compare.py](compare.py) with that log path before removing the build outputs.

[Watch the 24-second recap](demo.mp4).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff byteedit manifestguard treesources commitsources commitreview commitedit parentedit parentbuild baselinebuild branchtip branchbuild pinnedbuild commitmessage messagebuild commitidentity identitybuild indexabletree treebuild treeindex treeindexwrite treeinstall sourceinstall commitinstall branchinstall indexreceipt exportreceipt ancestorinstall ancestorreceipt ancestorbuild buildinputs tipbuild installbuild exportbuild pairbuild encoderbuild helperbuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/helperbuild/check.sh negative
docker exec "$box" bash /rt/rattle/helperbuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|byteedit|manifestguard|treesources|commitsources|commitreview|commitedit|parentedit|parentbuild|baselinebuild|branchtip|branchbuild|pinnedbuild|commitmessage|messagebuild|commitidentity|identitybuild|indexabletree|treebuild|treeindex|treeindexwrite|treeinstall|sourceinstall|commitinstall|branchinstall|indexreceipt|exportreceipt|ancestorinstall|ancestorreceipt|ancestorbuild|buildinputs|tipbuild|installbuild|exportbuild|pairbuild|encoderbuild|helperbuild)/' evidence/helperbuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../helperbuild/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
