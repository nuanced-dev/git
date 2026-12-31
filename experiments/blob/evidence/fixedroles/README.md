# M140 · Fix the six fixture commits

[M139](../rolepin/README.md) checks a selected package against a commit ID supplied by the host. The host could switch the role, executable, verdict, source approval and pin mapping together. The [M140 specification](../../fixedroles/specs/Lib.antt) fixes the six test commit IDs and requires every supplied ID to match, including the five outside the requested role.

## Proof and scope

Under the declared scratch space requirements the [checker](../../fixedroles/src/lib.rt) accepts exactly when the six comparisons and M139 conditions hold. We transcribed the specification constants from M139's recorded Git observations and the executable literals from its fixture table. The [test](../../fixedroles/test.py) recreates each commit with Git and checks its full ID. The [build](build.log) passed. Removing the fixed reader ID comparison [failed the proof](negative.log).

The [adapter](../../fixedroles/main.rs) retains the M139 packet. Its first 240 bytes hold six 40-byte commit IDs in order for checkoutall, branchinstall, treeindexwrite, checkoutfile, indexsnapshot and looseread. The packet limit is 60,002,400 bytes. The profile retains attached branches, loose SHA-1 object bodies up to 9,999 bytes, one to 128 regular files at most two components deep and synthetic version 2 indexes without extensions.

## Trust boundary

This policy applies only to these six fixture revisions. A legitimate source change requires reviewing the new IDs and rebuilding the checker. The proof establishes agreement with the chosen constants. It does not establish who approved the constants or built a binary. The [host](../../fixedroles/files.py) still supplies verdicts and observations and must keep files stable through execution. The proof and compilation toolchain, packet parsing, hashing, file collection and process launch remain trusted.

## Results

[Watch the 24-second recap](demo.mp4) or inspect the [full run](checked.log).

- M140 refused all six coordinated policy swaps and 30 one-digit edits to unselected pins that M139 accepted. For each role, we also copied a different tool's executable into both the candidate list and the verdict list under the selected name. All six mislabeled pairs passed. The test submitted these bytes to the checker without executing the substitutions.
- All 49 existing executables and 12 fresh builds matched their respective verdicts. All six recovered suites passed. The [upstream tests](upstream.log) recorded 163 passes and two filesystem-specific skips across nine suites on Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`. We checked 651 source hashes, including 643 against the previous public tree.
- The [ELF comparison](compare.log) found identical code sections in all six pairs of builds. Complete binaries differed at 15 or 16 positions in the GNU build ID and read-only data containing the generated source path. To reproduce the comparison, run [compare.py](compare.py) with the combined check log path inside the container before removing the build outputs.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff byteedit manifestguard treesources commitsources commitreview commitedit parentedit parentbuild baselinebuild branchtip branchbuild pinnedbuild commitmessage messagebuild commitidentity identitybuild indexabletree treebuild treeindex treeindexwrite treeinstall sourceinstall commitinstall branchinstall indexreceipt exportreceipt ancestorinstall ancestorreceipt ancestorbuild buildinputs tipbuild installbuild exportbuild pairbuild encoderbuild helperbuild snapshotbuild readerbuild verdictbuild toolset setbuild rolebuild rolepin fixedroles |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/fixedroles/check.sh negative
docker exec "$box" bash /rt/rattle/fixedroles/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|byteedit|manifestguard|treesources|commitsources|commitreview|commitedit|parentedit|parentbuild|baselinebuild|branchtip|branchbuild|pinnedbuild|commitmessage|messagebuild|commitidentity|identitybuild|indexabletree|treebuild|treeindex|treeindexwrite|treeinstall|sourceinstall|commitinstall|branchinstall|indexreceipt|exportreceipt|ancestorinstall|ancestorreceipt|ancestorbuild|buildinputs|tipbuild|installbuild|exportbuild|pairbuild|encoderbuild|helperbuild|snapshotbuild|readerbuild|verdictbuild|toolset|setbuild|rolebuild|rolepin|fixedroles)/' evidence/fixedroles/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../fixedroles/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
