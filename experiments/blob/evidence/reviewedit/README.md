# M96 · Verify the version change in both recovered exports

The two files in the M92 review change the protocol digit from ASCII 1 to 2. Reversing the revisions produces the same name-status report. So does adding another edit inside a file already on that list. This [checker](../../reviewedit/src/lib.rt) checks both the reviewed paths and the directed changes to their contents.

## Scope and trust

The total predicate accepts exactly the [specified relation](../../reviewedit/specs/Lib.antt). M94 checks the manifests, listings, exports, protocol byte and modification report together. The new search requires an aligned pair of bodies for each named file. M95 requires the 1 to 2 substitution at zero-based byte 557 in `specs/Lib.antt` and 337 in `src/lib.rt`. Every other byte must agree between the revisions.

These offsets apply to the specific [M92 package](../../reviewbuild). The predicate checks the difference between supplied snapshots. It cannot detect identical changes to both versions outside those offsets or establish that the bytes have a particular meaning in source code. Both manifests have the same ordered paths, at most 128 regular files and bodies of at most 9,999 bytes each.

The [fixture](../../reviewedit/test.py) uses disposable SHA-1 repositories and fresh package labels in an existing Rattle workspace. Python supplies the inputs and associates them with the commits. The M91 report generator and the pair checker run separately. Filesystem access, hashing, compression, packet parsing, specifications and the toolchain remain trusted. Candidate scripts run with Git absent from PATH. The independent repository and inspections use Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

## Evidence

The [optimized build](build.log) passed. Skipping the implementation edit check [failed the theorem](negative.log). Git passed 112 [upstream tests](upstream.log) with two filesystem-specific skips.

The [checked run](checked.log) matched 36 executables to their verdicts. Both histories matched Git at the root (13 objects) and child (19 objects) and passed strict fsck. Each recovered export contained all eight files. Both fresh builds matched their respective verdicts, produced distinct machine code and rejected 27 challenges each.

The [24-second demo](demo.mp4) shows why the direction matters. M94 accepted reversed revisions and ten further edits within the two approved paths. M96 refused all eleven while accepting the original pair. The test also rejected hidden changes to other files, expanded scope and eleven unchanged, version, report or export faults.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff reviewpair byteedit reviewedit |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/reviewedit/check.sh negative
docker exec "$box" bash /rt/rattle/reviewedit/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|reviewpair|byteedit|reviewedit)/' evidence/reviewedit/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh` in the test directory.
The [check script](../../reviewedit/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
