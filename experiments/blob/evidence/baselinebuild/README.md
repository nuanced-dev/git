# M104 · Compare the parent with trusted source files

A one-byte change to both versions of a file disappears from the diff. The [checker](../../baselinebuild/src/lib.rt) also compares the complete committed parent sources against a baseline supplied separately from the two commits and exports.

## Proof and trust

Given the declared scratch space, the total checker accepts exactly the [specified relation](../../baselinebuild/specs/Lib.antt). [M103](../parentbuild/README.md) checks the sole parent, both committed source snapshots, the two approved version edits, their report and both exported file sets. [M46](../rebuild/README.md) requires the ordered baseline to equal the same parent source list path for path and byte for byte.

The caller must supply an authentic baseline. The [fixture](../../baselinebuild/test.py) records the expected eight-file M92 parent before staging. The baseline check concerns file contents and paths. It cannot establish the provenance of the reference files or distinguish different histories with identical sources and the required parent link.

The scope remains regular files with at most two path components, at most 128 files and supported loose SHA-1 object bodies up to 9,999 bytes. The edit offsets are specific to M92. The host supplies digests and enumerates files. The proof relies on hashing, compression, filesystem operations, packet handling, the specifications and toolchain. The harness assumes stable files between checking and compiling. The fresh package labels share a Rattle workspace and its existing dependencies.

## Evidence

The [optimized build](build.log) passed. Skipping the baseline comparison [failed the proof](negative.log). Five [upstream suites](upstream.log) passed 112 tests with two filesystem-specific skips. The oracle and repository inspections use Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` in disposable repositories.

The [checked run](checked.log) matched 36 executables to their full verdicts byte for byte. The candidate histories matched Git at the root (13 objects) and child (19 objects) and passed strict fsck. Both recovered indexes and all eight files per export matched Git. All 468 input hashes matched, including 460 from the queued parent.

Appending one byte to main.rs in both alternate commits and exporting both versions preserved the Git modification report. M103 accepted this pair. M104 rejected it against the clean reference and accepted it when given the altered baseline. Five other incorrect baseline manifests failed. The [24-second demo](demo.mp4) shows this trust boundary.

Only the clean pair went through the two fresh builds. Each executable matched its verdict and rejected 27 challenges including the other version. Their machine code differed.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff byteedit manifestguard treesources commitsources commitreview commitedit parentedit parentbuild baselinebuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/baselinebuild/check.sh negative
docker exec "$box" bash /rt/rattle/baselinebuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|byteedit|manifestguard|treesources|commitsources|commitreview|commitedit|parentedit|parentbuild|baselinebuild)/' evidence/baselinebuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh` in the test directory.
The [check script](../../baselinebuild/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
