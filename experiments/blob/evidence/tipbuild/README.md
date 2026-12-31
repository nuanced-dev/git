# M127 · Rebuild the branch checker from Git

The [fixture](../../tipbuild/test.py) stages the eight files of [M105](../../branchtip/BUILD.bazel) in a disposable repository, commits them and compares the reachable object graph with independent Git. It breaks the working copy and removes the fixture index before recovering the package through M123 and M68. The recovered sources include the original branch checker, specification, proof, adapter and tests.

## Proof and trust

With the declared scratch space, the [total checker](../../tipbuild/src/lib.rt) accepts exactly the [specified conjunction](../../tipbuild/specs/Lib.antt). [M126](../buildinputs/README.md) checks the pinned ancestor, branch, committed sources, installed index, expected manifest, export and build directory. M105 checks a second symbolic HEAD and loose branch value against the same expected name and tip.

The [host](../../tipbuild/files.py) captures the first packet before compilation. The fixture compares it with a fresh capture after compilation and supplies later observations to the checker. Matching endpoints cannot establish continuous stability. A switch away and back is deliberately accepted. The proof does not establish atomicity, authentication, the timing of observations or which files the compiler consumed.

The caller supplies trusted expectations. The host reads files, inflates objects, computes digests and assembles packets. The proof assumes the specifications and toolchain. This rehearsal rebuilds one package under a fresh label with shared Rattle dependencies. The supported profile covers short attached branches, loose SHA-1 object bodies up to 9,999 bytes, at most two path components, 1 to 128 regular files and synthetic version 2 indexes.

## Evidence

The [build](build.log) passed. Omitting the later branch comparison [failed the proof](negative.log). Nine [upstream suites](upstream.log) passed 163 tests with two filesystem-specific skips at Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

The [checked run](checked.log) matched all 43 tested executable copies to their verdicts. All 577 local input hashes matched, including 569 checked against the queued parent. The candidate and Git agreed on all 13 reachable objects and strict fsck passed. All eight files matched Git's export. The rebuilt branch checker matched its verdict byte for byte, and the captured packages agreed before and after compilation.

The new checker, original branch checker and rebuilt executable refused a different branch at the same tip, an advanced main branch and detached HEAD. All accepted the restored main branch. The [recovered suite](../../branchtip/test.py) matched four attached observations against Git and rejected seven invalid names and all 107 strict packet prefixes. The [24-second demo](demo.mp4) recaps the results.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff byteedit manifestguard treesources commitsources commitreview commitedit parentedit parentbuild baselinebuild branchtip branchbuild pinnedbuild commitmessage messagebuild commitidentity identitybuild indexabletree treebuild treeindex treeindexwrite treeinstall sourceinstall commitinstall branchinstall indexreceipt exportreceipt ancestorinstall ancestorreceipt ancestorbuild buildinputs tipbuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/tipbuild/check.sh negative
docker exec "$box" bash /rt/rattle/tipbuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|byteedit|manifestguard|treesources|commitsources|commitreview|commitedit|parentedit|parentbuild|baselinebuild|branchtip|branchbuild|pinnedbuild|commitmessage|messagebuild|commitidentity|identitybuild|indexabletree|treebuild|treeindex|treeindexwrite|treeinstall|sourceinstall|commitinstall|branchinstall|indexreceipt|exportreceipt|ancestorinstall|ancestorreceipt|ancestorbuild|buildinputs|tipbuild)/' evidence/tipbuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../tipbuild/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
