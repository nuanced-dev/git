# M129 · Rebuild checkout and export its own sources

The [fixture](../../exportbuild/test.py) commits the nine files of [M68](../../checkoutall/BUILD.bazel) in a disposable repository. It damages a working file, discards the index and uses M119 and M68 to recover the package. A fresh build produces a new checkout executable. M119 installs a second index. The recovered Python adapter calls the rebuilt executable to check the export plan before writing files into a new output directory.

## Proof and trust

Given the declared capacities, the [total checker](../../exportbuild/src/lib.rt) accepts exactly the [specified conjunction](../../exportbuild/specs/Lib.antt). [M128](../installbuild/README.md) checks the pinned sources, first export, build directory, two branch observations and both indexes. M69 checks each path under `out/` and its exact contents in the second export against the same committed sources.

The [host](../../exportbuild/files.py) supplies expectations, observations and digests. It reads and inflates objects, enumerates and writes files, and prepares packets. The proof assumes the specifications and toolchain. It cannot establish who wrote the files or whether state changed between observations. The package shares the Rattle workspace, index installer, object readers and individual path helpers.

The profile covers short attached branches, loose SHA-1 object bodies up to 9,999 bytes, 1 to 128 regular files with at most two path components and synthetic version 2 indexes without extensions. Export comparisons cover paths and bytes. They exclude empty directories and metadata.

## Evidence

The [build](build.log) passed. Bypassing the second export comparison [failed the proof](negative.log). Nine [upstream suites](upstream.log) passed 163 tests with two filesystem-specific skips on Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

The [checked run](checked.log) matched all 45 tested executable copies to their verdicts. All 587 local input hashes matched, including 579 checked against the queued parent. The independent repositories agreed on 14 reachable objects and strict fsck passed. The rebuilt checkout executable matched its verdict. The second installation matched all 728 index bytes. The rebuilt checkout exported all nine of its own files byte for byte like Git.

The checker refused a missing proof, changed proof bytes, an extra file and a renamed proof. The [recovered tests](../../checkoutall/test.py) matched three Git exports, accepted 128 planned entries and rejected 11 altered or invalid plans. A damaged final blob left no output. The [24-second demo](demo.mp4) recaps the results.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff byteedit manifestguard treesources commitsources commitreview commitedit parentedit parentbuild baselinebuild branchtip branchbuild pinnedbuild commitmessage messagebuild commitidentity identitybuild indexabletree treebuild treeindex treeindexwrite treeinstall sourceinstall commitinstall branchinstall indexreceipt exportreceipt ancestorinstall ancestorreceipt ancestorbuild buildinputs tipbuild installbuild exportbuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/exportbuild/check.sh negative
docker exec "$box" bash /rt/rattle/exportbuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|byteedit|manifestguard|treesources|commitsources|commitreview|commitedit|parentedit|parentbuild|baselinebuild|branchtip|branchbuild|pinnedbuild|commitmessage|messagebuild|commitidentity|identitybuild|indexabletree|treebuild|treeindex|treeindexwrite|treeinstall|sourceinstall|commitinstall|branchinstall|indexreceipt|exportreceipt|ancestorinstall|ancestorreceipt|ancestorbuild|buildinputs|tipbuild|installbuild|exportbuild)/' evidence/exportbuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../exportbuild/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
