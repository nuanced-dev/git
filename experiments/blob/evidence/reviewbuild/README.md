# M92 · Review and rebuild two committed checker revisions

The [fixture](../../reviewbuild/test.py) creates two versions of this eight-file package. Version 1 requires a protocol byte of 1. Version 2 requires 2. Only the specification and implementation change. The test stages each revision, publishes it to a private disposable branch and compares the history against a separate Git repository. It edits the worktree again before asking M91 for the committed diff.

## Scope and trust

The [total predicate](../../reviewbuild/src/lib.rt) accepts exactly the conjunction in the [specification](../../reviewbuild/specs/Lib.antt). The version byte must match, the supplied NUL-delimited report must contain exactly the two modifications below in order, and the supplied listing and exported files must match the expected manifest under the M72 rules.

```text
M  specs/Lib.antt
M  src/lib.rt
```

The fixture passes the same transition report to both checkers. It compares the M91 bytes with Git and an explicit expectation. M91 and the package checker run separately. Python binds the report to these revisions, selects the expected sources, orchestrates the builds and compares the results. The proof does not establish that an arbitrary supplied report describes the supplied manifests. Object I/O, hashing, compression, the toolchain and the specifications remain trusted.

This exercises a bounded package rebuild in an existing Rattle workspace. Dependencies and the compiler are already installed. The checker sources sit at the temporary repository root so that paths fit M91's two-level limit. Rebuilding uses new package labels. Only the fixture's temporary indexes are discarded. The candidate scripts run with Git absent from PATH. The oracle and independent inspections use pinned Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

## Evidence

The [optimized build](build.log) passed. Ignoring the change report [failed the theorem](negative.log). Git passed 112 [upstream tests](upstream.log) with two filesystem-specific skips.

The [checked run](checked.log) matched 34 executables to their verdicts. All 410 package input hashes matched locally, including 402 dependencies matched against the public parent. The root and child histories matched Git across 13 and 19 reachable objects respectively. Strict fsck passed. M91 returned exactly the two expected changes, byte for byte with Git.

Both recovered indexes and exports matched Git for all eight files. Each fresh build matched its own verdict and rejected 27 challenges, including the other version byte and six altered reports. The two executables had distinct machine code in their `.text` sections.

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
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/reviewbuild/check.sh negative
docker exec "$box" bash /rt/rattle/reviewbuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff)/' evidence/reviewbuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh` in the test directory.
The [check script](../../reviewbuild/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
