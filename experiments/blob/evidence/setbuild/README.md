# M137 · Match each executable to its role

A valid reader and its matching verdict can still be the wrong choice for checkout. The [specification](../../setbuild/specs/Lib.antt) requires the [complete M136 roster](../toolset/README.md), equality between the selected bytes and the entry for the requested role, and the [M135 recovery and verdict conditions](../verdictbuild/README.md) for the same bytes.

## Proof and scope

Under the declared buffer bounds the [checker](../../setbuild/src/lib.rt) accepts exactly that conjunction. The lookup decreases the list length and rejects a missing role. The fixed order rules out duplicate names. The [build](build.log) passed. Removing the lookup [failed the proof](negative.log).

The [adapter](../../setbuild/main.rs) prefixes the M135 packet with two M136 lists and a role with a two-byte big-endian length. It limits total input to 47,000,000 bytes. Each tool may occupy 1 through 1,048,576 bytes. Recovery retains the loose SHA-1 profile with object bodies up to 9,999 bytes, attached branches, one to 128 regular files at most two components deep and synthetic version 2 indexes without extensions.

The [test](../../setbuild/test.py) checks all six first-generation selections before each recovery. Pending second copies use expected rows during preflight. Final checks use the captured second copies and all six second-generation verdicts before running the selected recovered suite.

## Trust boundary

The [host](../../setbuild/files.py) chooses the requested role and package, retains verdicts by name, supplies observations and runs executables. It must associate each package with the right role and keep files stable through execution. Coordinated replacement of a candidate and its trusted verdict can still pass. The theorem covers typed inputs and assumes the proof and build toolchain. File collection, parsing, hashing and process launch remain trusted. No authentication or atomic launch is established.

## Results

[Watch the 24-second recap](demo.mp4) or inspect the [full run](checked.log).

- All 46 existing executables and 12 fresh builds matched their respective verdicts. All six recovered suites passed. Both recoveries produced identical indexes and exports matching Git for every package.
- The checker rejected all 18 first-generation role challenges across the six tools. These included a valid executable and matching verdict requested under another role, crossed verdicts and a shared omission. It also refused 36 executable changes across the two generations.
- The [upstream tests](upstream.log) recorded 163 passes and two filesystem-specific skips across nine suites on Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`. We checked 633 source hashes, including 624 against the previous public tree.

The [ELF comparison](compare.log) found identical code sections across generations. Each pair of complete executables differed in 16 bytes, eight in the GNU build ID and eight in the generated source path in read-only data. To reproduce this observation, run [compare.py](compare.py) with the path to the combined check log in the build container before removing the outputs.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff byteedit manifestguard treesources commitsources commitreview commitedit parentedit parentbuild baselinebuild branchtip branchbuild pinnedbuild commitmessage messagebuild commitidentity identitybuild indexabletree treebuild treeindex treeindexwrite treeinstall sourceinstall commitinstall branchinstall indexreceipt exportreceipt ancestorinstall ancestorreceipt ancestorbuild buildinputs tipbuild installbuild exportbuild pairbuild encoderbuild helperbuild snapshotbuild readerbuild verdictbuild toolset setbuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/setbuild/check.sh negative
docker exec "$box" bash /rt/rattle/setbuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|byteedit|manifestguard|treesources|commitsources|commitreview|commitedit|parentedit|parentbuild|baselinebuild|branchtip|branchbuild|pinnedbuild|commitmessage|messagebuild|commitidentity|identitybuild|indexabletree|treebuild|treeindex|treeindexwrite|treeinstall|sourceinstall|commitinstall|branchinstall|indexreceipt|exportreceipt|ancestorinstall|ancestorreceipt|ancestorbuild|buildinputs|tipbuild|installbuild|exportbuild|pairbuild|encoderbuild|helperbuild|snapshotbuild|readerbuild|verdictbuild|toolset|setbuild)/' evidence/setbuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../setbuild/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
