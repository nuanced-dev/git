# M133 · Rebuild the index snapshot helper

[M132](../helperbuild/README.md) used a shared executable to read staged entries. The [fixture](../../snapshotbuild/test.py) commits that reader, both checkout packages, the index encoder and the installer separately. It compares reachable objects with pinned Git, damages a working file and removes the index in each fixture. The original tools recover all five packages for fresh builds.

During the second recovery the fixture removes the snapshot reader and the single-file helper in turn. Each time, checkout must fail before creating the output directory. The fixture links the freshly built executable into that location and checks the inode before retrying. The recovered checkout adapter imports the original Python modules for both helpers.

## Proof and trust

Under the declared buffer bounds the [checker](../../snapshotbuild/src/lib.rt) accepts exactly the [specified conjunction](../../snapshotbuild/specs/Lib.antt). M132 checks the pinned sources, independent Git export, both candidate exports, both build directories, two branch observations, both indexes and the first replay directory. M46 checks the second replay directory against the same committed sources.

The host records each replay directory after copying the package and before adding the executable and extracted code. Preliminary tests use the expected manifest for the pending second copy. After compilation the checker receives the actual second copy before the recovered suite runs.

The [host](../../snapshotbuild/files.py) supplies expectations, digests, object frames and filesystem observations. It establishes which files and executables the test uses. The proof assumes the specifications and toolchain. The observations require stable private repositories and cannot detect transient changes. Both generations share the Rattle workspace, object readers and index lookup. Executable comparisons and recovered tests are empirical.

The profile covers short attached branches, loose SHA-1 object bodies up to 9,999 bytes, 1 to 128 regular files with at most two path components and synthetic version 2 indexes without extensions. File comparisons exclude empty directories and metadata.

## Evidence

The [build](build.log) passed. Bypassing the second replay source comparison [failed the proof](negative.log).

The [run](checked.log) matched 46 executables and ten fresh builds to their verdicts. The five object graphs matched Git with 14, 13, 13, 14 and 14 objects. Removing the encoder left no index or lock. Removing either checkout helper left no output directory. After restoring the helpers, all five indexes matched their first versions and all exports matched Git. Each fixture rejected swapped, incomplete and edited sources in both replay manifests. All five recovered suites passed. We checked 613 source hashes including 605 against the previous public tree.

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
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff byteedit manifestguard treesources commitsources commitreview commitedit parentedit parentbuild baselinebuild branchtip branchbuild pinnedbuild commitmessage messagebuild commitidentity identitybuild indexabletree treebuild treeindex treeindexwrite treeinstall sourceinstall commitinstall branchinstall indexreceipt exportreceipt ancestorinstall ancestorreceipt ancestorbuild buildinputs tipbuild installbuild exportbuild pairbuild encoderbuild helperbuild snapshotbuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/snapshotbuild/check.sh negative
docker exec "$box" bash /rt/rattle/snapshotbuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|byteedit|manifestguard|treesources|commitsources|commitreview|commitedit|parentedit|parentbuild|baselinebuild|branchtip|branchbuild|pinnedbuild|commitmessage|messagebuild|commitidentity|identitybuild|indexabletree|treebuild|treeindex|treeindexwrite|treeinstall|sourceinstall|commitinstall|branchinstall|indexreceipt|exportreceipt|ancestorinstall|ancestorreceipt|ancestorbuild|buildinputs|tipbuild|installbuild|exportbuild|pairbuild|encoderbuild|helperbuild|snapshotbuild)/' evidence/snapshotbuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../snapshotbuild/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
