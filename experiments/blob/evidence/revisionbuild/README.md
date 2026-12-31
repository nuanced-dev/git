# M74 · Recover and rebuild two checker revisions

A build accepts exactly its protocol byte and a complete M72 manifest with matching listing, export names and contents. The current version uses byte 2. The disposable parent fixture uses byte 1 in both the specification and implementation. The byte distinguishes executable behavior. It does not authenticate a commit.

Commit two complete packages, recover each from a missing index via its first-parent distance and compare each with independent Git. Build each export under its own fresh label. Require both verdicts and reject swapped versions, mismatched contents and extra files. Keep local edits out of both exports.

## Scope and trust

The [specification](../../revisionbuild/specs/Lib.antt) binds a byte to the [M72 manifest relation](../headbuild/README.md). The [implementation](../../revisionbuild/src/lib.rt) checks the supplied version, ordered names, prefixed export paths and file bytes. After a [syntax error](build.log) in the first generated call, the [corrected build](fixed.log) passed. The [negative control](negative.log) bypassed the version comparison and failed its theorem.

The [test](../../revisionbuild/test.py) constructs version 1 by changing the protocol constant in both the source and specification of version 2. Both revisions are complete eight-file packages in private fixture histories. The harness uses Git to inspect reachable objects and supply independent references for listings, index rows and exports. The candidate commands run with an empty command search path.

The theorem starts at supplied inputs. Python orchestration, Rust input framing, filesystem operations, hashing, compression, toolchain and specifications remain trusted. The build recovers one checker package and uses the existing compiler and dependency workspace. The exercise assumes stable private SHA-1 loose objects and refs, regular stage-zero files, no filters or hooks and a missing index for each recovery.

## Evidence

The reference Git revision is `dec13ab65fd1479d0d70a320aeac692fd289dcf2`. The [upstream suites](upstream.log) passed 56 tests and skipped two filesystem-specific cases.

The [checked run](checked.log) matched all 33 original executables to their verdicts. All 331 package input hashes matched locally, including 323 verified against the published parent. Git agreed on all 14 reachable objects at the root and 21 at the child. Strict fsck passed.

After discarding the test indexes, both recoveries matched Git’s stage listings and exported all eight files byte for byte. Both fresh builds matched their respective verdicts and produced distinct machine code. Each accepted two valid inputs and rejected 21 challenges, including the other version’s protocol byte and the other revision’s files paired with its own expected manifest.

[Watch the 24-second test recap](demo.mp4).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor revisionbuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/revisionbuild/check.sh negative
docker exec "$box" bash /rt/rattle/revisionbuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|revisionbuild)/' evidence/revisionbuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh` in the test directory.
The [check script](../../revisionbuild/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This creates private test repositories and installs temporary indexes.
