# M139 · Pin each tool to a source commit

In [M138](../rolebuild/README.md), changing the selected tool and swapping its approval list with another tool's list could leave the original source package in place. The [specification](../../rolepin/specs/Lib.antt) now requires the recovered commit ID to equal the independent pin for the selected role. It retains the executable roster, verdict, source approval and recovery conditions.

## Proof and scope

Under the declared scratch space requirements the [checker](../../rolepin/src/lib.rt) accepts exactly that conjunction. The role must occur in the fixed six-tool roster. Each call checks the pin and source approval for the requested role. The [build](build.log) passed. Removing the reader pin check [failed the proof](negative.log).

The [adapter](../../rolepin/main.rs) reads six 40-byte commit IDs followed by the M138 packet, up to 60,002,400 bytes total. The order is checkoutall, branchinstall, treeindexwrite, checkoutfile, indexsnapshot and looseread. The inherited profile uses attached branches, loose SHA-1 object bodies up to 9,999 bytes, one to 128 regular files at most two components deep and synthetic version 2 indexes without extensions.

## Trust boundary

The [test](../../rolepin/test.py) fixes the expected IDs before recovery. We derived them in separate disposable Git repositories with regular file modes, fixed author and committer metadata and the root message `root`. Each run also rebuilds these commits with Git and compares their full IDs with the constants.

The [host](../../rolepin/files.py) supplies the pin mapping, source approvals and verdicts. It must retain them independently and keep files stable between checking and execution. Changing all trusted inputs together can still pass. The theorem concerns supplied typed observations. It assumes the proof and build toolchain and leaves packet parsing, hashing, file collection and execution to the host. This check does not authenticate the pins or prove atomic execution.

## Results

[Watch the 24-second recap](demo.mp4) or inspect the [full run](checked.log).

- All six coordinated swaps of tool, role, verdict and source approval passed M138 and failed M139 under the original pins. The checker also rejected six crossed pins and six one-digit edits. Swapping the pins together with the tool and approvals passed for all six roles.
- All 48 existing executables and 12 fresh builds matched their own verdicts. All six recovered suites passed. The [upstream tests](upstream.log) recorded 163 passes and two filesystem-specific skips across nine suites on Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`. We checked 645 source hashes, including 637 against the previous public tree.
- The [ELF comparison](compare.log) found identical code sections in all six pairs. Each complete executable differed from its other build at 15 or 16 positions in the GNU build ID and the generated source path in read-only data. To repeat the comparison, run [compare.py](compare.py) with the combined check log path in the container before removing the build outputs.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff byteedit manifestguard treesources commitsources commitreview commitedit parentedit parentbuild baselinebuild branchtip branchbuild pinnedbuild commitmessage messagebuild commitidentity identitybuild indexabletree treebuild treeindex treeindexwrite treeinstall sourceinstall commitinstall branchinstall indexreceipt exportreceipt ancestorinstall ancestorreceipt ancestorbuild buildinputs tipbuild installbuild exportbuild pairbuild encoderbuild helperbuild snapshotbuild readerbuild verdictbuild toolset setbuild rolebuild rolepin |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/rolepin/check.sh negative
docker exec "$box" bash /rt/rattle/rolepin/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|byteedit|manifestguard|treesources|commitsources|commitreview|commitedit|parentedit|parentbuild|baselinebuild|branchtip|branchbuild|pinnedbuild|commitmessage|messagebuild|commitidentity|identitybuild|indexabletree|treebuild|treeindex|treeindexwrite|treeinstall|sourceinstall|commitinstall|branchinstall|indexreceipt|exportreceipt|ancestorinstall|ancestorreceipt|ancestorbuild|buildinputs|tipbuild|installbuild|exportbuild|pairbuild|encoderbuild|helperbuild|snapshotbuild|readerbuild|verdictbuild|toolset|setbuild|rolebuild|rolepin)/' evidence/rolepin/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../rolepin/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
