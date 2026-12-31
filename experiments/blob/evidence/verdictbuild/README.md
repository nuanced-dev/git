# M135 · Check executable bytes against the saved verdict

[M134](../readerbuild/README.md) checks fresh observations of the replay sources. This [fixture](../../verdictbuild/test.py) also saves each build's verdict in memory and reads the executable from the replay directory again before recovery or testing. It exercises the installer, encoder, staged entry reader, loose object reader and both checkout tools in disposable repositories.

For each generation the host flips the last byte of each executable, truncates it and substitutes another executable. First-generation substitutions use a different tool. Second-generation substitutions prefer the first build of the same tool when its full bytes differ. The test restores the original bytes in a cleanup block and requires a successful check before proceeding. It never runs the altered files.

## Proof and trust

Under the declared buffer bounds the [checker](../../verdictbuild/src/lib.rt) accepts exactly the [specified conjunction](../../verdictbuild/specs/Lib.antt). The M134 recovery conditions must hold and the supplied executable and verdict must be equal as entire byte lists. The [adapter](../../verdictbuild/main.rs) additionally requires each file to contain 1 to 1,048,576 bytes.

The [host](../../verdictbuild/files.py) supplies both byte lists, selects the verdict for each build and runs the tools. Equal inputs alone cannot establish the origin of a verdict or detect a coordinated replacement of both lists. The test assumes a trusted build toolchain and stable private directories between observation and execution. No atomic execution or authentication claim follows. The comparisons across generations and the recovered suites are empirical.

Each preflight uses the first export and expected rows for pending copies. Final validation uses both build and replay observations, the recovered index and exports, and the second executable with its own verdict. The profile retains M134's short attached branches, loose SHA-1 object bodies up to 9,999 bytes, one to 128 regular files at most two components deep and synthetic version 2 indexes without extensions.

## Evidence

The [initial proof attempt](first-proof.log) left slice equality unproved. The [proof](../../verdictbuild/proofs/Lib.antt) now uses the standard `same_bytes` lemma and the [build](build.log) passed.

Bypassing the executable comparison [failed the proof](negative.log). Nine [upstream suites](upstream.log) passed 163 tests with two filesystem-specific skips on Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

The [run](checked.log) matched 46 existing executables and 12 fresh builds to their verdicts. The checker rejected all 36 executable changes across both generations. In the second generation it rejected each earlier build of the same tool, even though the extracted `.text` bytes matched. All six recovered suites passed after restoration. We checked 623 source hashes including 615 against the previous public tree.

The [ELF comparison](compare.log) found 16 differing bytes per pair, eight in the GNU build ID and eight in read-only data containing the generated source path. The full binaries therefore differed. To repeat the comparison, save the successful check script's combined output as `checked.log` in the container and run [compare.py](compare.py) with that log path before removing the build outputs.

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
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff byteedit manifestguard treesources commitsources commitreview commitedit parentedit parentbuild baselinebuild branchtip branchbuild pinnedbuild commitmessage messagebuild commitidentity identitybuild indexabletree treebuild treeindex treeindexwrite treeinstall sourceinstall commitinstall branchinstall indexreceipt exportreceipt ancestorinstall ancestorreceipt ancestorbuild buildinputs tipbuild installbuild exportbuild pairbuild encoderbuild helperbuild snapshotbuild readerbuild verdictbuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/verdictbuild/check.sh negative
docker exec "$box" bash /rt/rattle/verdictbuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|byteedit|manifestguard|treesources|commitsources|commitreview|commitedit|parentedit|parentbuild|baselinebuild|branchtip|branchbuild|pinnedbuild|commitmessage|messagebuild|commitidentity|identitybuild|indexabletree|treebuild|treeindex|treeindexwrite|treeinstall|sourceinstall|commitinstall|branchinstall|indexreceipt|exportreceipt|ancestorinstall|ancestorreceipt|ancestorbuild|buildinputs|tipbuild|installbuild|exportbuild|pairbuild|encoderbuild|helperbuild|snapshotbuild|readerbuild|verdictbuild)/' evidence/verdictbuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../verdictbuild/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
