# M138 · Check the source package for each role

A reviewer can have a complete roster, a valid executable and the right verdict for that executable while looking at the wrong source package. The [specification](../../rolebuild/specs/Lib.antt) adds six fixed approval lists to the [M137 conditions](../setbuild/README.md). The selected role determines which list must match the committed paths and bodies in order. M137 already requires the requested role to appear in the complete roster.

## Proof and scope

Under the stated scratch space requirements the [checker](../../rolebuild/src/lib.rt) accepts exactly the specified conjunction. It uses the M46 manifest comparison on the same sources supplied to the recovery check. The [build](build.log) passed. Removing the reader manifest check [failed the proof](negative.log).

The [adapter](../../rolebuild/main.rs) prefixes the M137 packet with six lists in order, one each for checkoutall, branchinstall, treeindexwrite, checkoutfile, indexsnapshot and looseread. Each list begins with a one-byte count up to 128. Each path and body carries a two-byte big-endian length. Total input is capped at 60,000,000 bytes. Recovery retains the loose SHA-1 profile with bodies up to 9,999 bytes, attached branches, one to 128 regular files at most two components deep and synthetic version 2 indexes without extensions.

## Trust boundary

The [test](../../rolebuild/test.py) snapshots the six approval lists from the original fixture packages before creating private repositories. This simulates a trusted approval source. Each call checks the selected list. The [host](../../rolebuild/files.py) must authenticate the inputs, keep the approvals and verdicts associated with their roles, and maintain stable files through execution. The check cannot detect a coordinated substitution that also changes the trusted approval mapping.

The theorem covers typed observations. It assumes the proof and compilation toolchain. Parsing, file collection, hashing and process launch remain trusted. The preflight uses expected rows for pending copies. Final checks use both generations of observations and the complete second roster before running each recovered suite.

## Results

[Watch the 24-second recap](demo.mp4) or inspect the [full run](checked.log).

- For each of the six packages, M137 accepted another tool with its own role and matching verdict. M138 rejected all six substitutions, six swapped approvals and six edited approvals. All six coordinated changes of role, executable, verdict and approval mapping passed, demonstrating why the host must protect the approval lists.
- All 47 existing executables and 12 fresh builds matched their own verdicts. All six recovered suites passed. The [upstream tests](upstream.log) recorded 163 passes and two filesystem-specific skips across nine suites on Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`. We checked 639 source hashes, including 631 against the previous public tree.
- The [ELF comparison](compare.log) found identical code sections for each pair of builds. Complete files differed at 15 or 16 positions in the GNU build ID and read-only data containing the generated source path. To repeat the comparison, run [compare.py](compare.py) with the combined check log path in the container before removing the build outputs.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff byteedit manifestguard treesources commitsources commitreview commitedit parentedit parentbuild baselinebuild branchtip branchbuild pinnedbuild commitmessage messagebuild commitidentity identitybuild indexabletree treebuild treeindex treeindexwrite treeinstall sourceinstall commitinstall branchinstall indexreceipt exportreceipt ancestorinstall ancestorreceipt ancestorbuild buildinputs tipbuild installbuild exportbuild pairbuild encoderbuild helperbuild snapshotbuild readerbuild verdictbuild toolset setbuild rolebuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/rolebuild/check.sh negative
docker exec "$box" bash /rt/rattle/rolebuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|byteedit|manifestguard|treesources|commitsources|commitreview|commitedit|parentedit|parentbuild|baselinebuild|branchtip|branchbuild|pinnedbuild|commitmessage|messagebuild|commitidentity|identitybuild|indexabletree|treebuild|treeindex|treeindexwrite|treeinstall|sourceinstall|commitinstall|branchinstall|indexreceipt|exportreceipt|ancestorinstall|ancestorreceipt|ancestorbuild|buildinputs|tipbuild|installbuild|exportbuild|pairbuild|encoderbuild|helperbuild|snapshotbuild|readerbuild|verdictbuild|toolset|setbuild|rolebuild)/' evidence/rolebuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../rolebuild/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
