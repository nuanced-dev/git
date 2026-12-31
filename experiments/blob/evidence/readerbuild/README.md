# M134 · Rebuild the loose object reader

[M133](../snapshotbuild/README.md) used a shared reader to load staged blobs. The [fixture](../../readerbuild/test.py) commits the loose object reader, index snapshot reader, both checkout packages, index encoder and installer separately. It compares reachable objects with pinned Git, damages a working file and removes the index in each fixture. The original tools recover all six packages for fresh builds.

The host edits and replaces each first-generation adapter in turn. It restores and checks the original bytes before running the recovered tools. It links the recovered Python reader into the temporary module directory and checks the inode. During the second recovery it removes each checkout helper in turn and requires failure before output creation. It then links the rebuilt executable into the expected location and retries.

## Proof and trust

Under the declared buffer bounds the [checker](../../readerbuild/src/lib.rt) accepts exactly the [specified conjunction](../../readerbuild/specs/Lib.antt). M133 checks the pinned sources, independent Git export, both candidate exports, both build and replay directories, two branch observations and both indexes. M46 checks an additional source manifest against those committed sources.

Before each recovery the host reads all six first-generation replay directories again, excluding only the generated candidate and extracted code. Preliminary checks reuse the first index and export and supply expected rows for pending copies. The final check uses the observed second index, export, build and replay manifests and reads the first replay sources again.

The [host](../../readerbuild/files.py) supplies expectations, digests, object frames and filesystem observations. It establishes which files and executables the test uses. This requires stable private repositories and cannot detect transient changes between checking and use. The proof assumes the specifications and toolchain. Both generations share the Rattle workspace, digest library, index lookup and other Python dependencies. Executable comparisons and recovered tests are empirical.

The profile covers short attached branches, loose SHA-1 object bodies up to 9,999 bytes, 1 to 128 regular files with at most two path components and synthetic version 2 indexes without extensions. File comparisons exclude empty directories and metadata.

## Evidence

The [build](build.log) passed. Bypassing the fresh source comparison [failed the proof](negative.log).

The [first run](stalled.log) stopped after four fresh builds. Bazel reported analysis of the fifth target and made no further visible progress for over eight minutes. We stopped the client and restarted the full test with the same sources and a separate Bazel output base. The partial log ends before cancellation and does not count toward the results.

The [isolated retry](checked.log) matched 46 existing executables and 12 fresh builds to their verdicts. All six packages rejected edited and substituted adapters before use. Missing readers stopped checkout before output creation. After restoring the helpers, all six indexes matched their first versions and all exports matched Git. All six recovered suites passed, including 28 Git comparisons for 14 loose objects. We checked 619 source hashes including 611 against the previous public tree.

Nine [upstream suites](upstream.log) passed 163 tests with two filesystem-specific skips on Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

Each pair of extracted `.text` sections matched. The [ELF comparison](compare.log) found 14 differing bytes for the single-file checkout and 16 for each other executable, confined to the GNU build ID and read-only data containing the generated source path. Full binaries differed. To repeat the comparison, save the successful check script's combined output as `checked.log` in the container and run [compare.py](compare.py) with that log path before removing the build outputs.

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
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff byteedit manifestguard treesources commitsources commitreview commitedit parentedit parentbuild baselinebuild branchtip branchbuild pinnedbuild commitmessage messagebuild commitidentity identitybuild indexabletree treebuild treeindex treeindexwrite treeinstall sourceinstall commitinstall branchinstall indexreceipt exportreceipt ancestorinstall ancestorreceipt ancestorbuild buildinputs tipbuild installbuild exportbuild pairbuild encoderbuild helperbuild snapshotbuild readerbuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/readerbuild/check.sh negative
docker exec "$box" bash /rt/rattle/readerbuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|byteedit|manifestguard|treesources|commitsources|commitreview|commitedit|parentedit|parentbuild|baselinebuild|branchtip|branchbuild|pinnedbuild|commitmessage|messagebuild|commitidentity|identitybuild|indexabletree|treebuild|treeindex|treeindexwrite|treeinstall|sourceinstall|commitinstall|branchinstall|indexreceipt|exportreceipt|ancestorinstall|ancestorreceipt|ancestorbuild|buildinputs|tipbuild|installbuild|exportbuild|pairbuild|encoderbuild|helperbuild|snapshotbuild|readerbuild)/' evidence/readerbuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../readerbuild/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
