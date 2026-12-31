# M130 · Recover and rebuild both tools twice

The [fixture](../../pairbuild/test.py) commits the nine checkout files and eight installer files in separate disposable repositories. It compares all reachable objects with pinned Git, damages a working file and removes the index in each fixture. The original tools recover both packages. The rebuilt installer and checkout tool then recover both packages again for a second compilation under fresh labels.

## Proof and trust

Under the declared buffer bounds the [checker](../../pairbuild/src/lib.rt) accepts exactly the [specified conjunction](../../pairbuild/specs/Lib.antt). [M129](../exportbuild/README.md) checks the pinned sources, two exports, first build directory, two branch observations and both indexes. M46 compares every path and byte in the second build directory against those same committed sources.

The [host](../../pairbuild/files.py) supplies expectations, digests, object frames and filesystem observations. It copies and runs executables. The proof assumes the specifications and toolchain. The observations require a stable private workspace and cannot detect transient changes. Both generations still share the Rattle workspace, index encoder, object readers and individual path helpers. The executable comparisons and recovered tests are empirical.

The profile covers short attached branches, loose SHA-1 object bodies up to 9,999 bytes, 1 to 128 regular files with at most two path components and synthetic version 2 indexes without extensions. File comparisons exclude empty directories and metadata.

## Evidence

The [build](build.log) passed. Bypassing the second build directory comparison [failed the proof](negative.log). Nine [upstream suites](upstream.log) passed 163 tests with two filesystem-specific skips on Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

The [run](checked.log) matched 45 executables to their verdicts and checked four fresh builds. The two object graphs matched Git with 14 and 13 objects. The rebuilt pair reproduced the 728-byte checkout index and 640-byte installer index, and both exports matched Git. Each checker run rejected the other package's manifest and a changed source file. Both second-generation suites passed. We checked 593 source hashes, including 585 files from the previous public tree.

Both generations had identical extracted `.text` bytes for each tool. The [ELF comparison](compare.log) found 16 differing bytes per executable across the GNU build ID and the generated source path in `.rodata`. These builds do not establish full binary reproducibility. To repeat the comparison, save the positive check script's combined output as `checked.log` in the container and run [compare.py](compare.py) with that log path before removing the build outputs.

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
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff byteedit manifestguard treesources commitsources commitreview commitedit parentedit parentbuild baselinebuild branchtip branchbuild pinnedbuild commitmessage messagebuild commitidentity identitybuild indexabletree treebuild treeindex treeindexwrite treeinstall sourceinstall commitinstall branchinstall indexreceipt exportreceipt ancestorinstall ancestorreceipt ancestorbuild buildinputs tipbuild installbuild exportbuild pairbuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/pairbuild/check.sh negative
docker exec "$box" bash /rt/rattle/pairbuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|byteedit|manifestguard|treesources|commitsources|commitreview|commitedit|parentedit|parentbuild|baselinebuild|branchtip|branchbuild|pinnedbuild|commitmessage|messagebuild|commitidentity|identitybuild|indexabletree|treebuild|treeindex|treeindexwrite|treeinstall|sourceinstall|commitinstall|branchinstall|indexreceipt|exportreceipt|ancestorinstall|ancestorreceipt|ancestorbuild|buildinputs|tipbuild|installbuild|exportbuild|pairbuild)/' evidence/pairbuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../pairbuild/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
