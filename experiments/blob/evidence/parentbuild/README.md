# M103 · Check both exports before rebuilding

The [checker](../../parentbuild/src/lib.rt) verifies both recovered file sets against the same parent and child whose changes it reviews. The [rehearsal](../../parentbuild/test.py) uses the eight-file M92 package. It writes two commits in a disposable repository, damages the working copy and discards the fixture indexes before recovering each revision independently.

## Proof and limits

Given the stated scratch capacities, the total checker accepts exactly the [specified relation](../../parentbuild/specs/Lib.antt). [M102](../parentedit/README.md) checks the sole parent, complete source snapshots, report and two directed version edits. [M69](../stagebuild/README.md) then requires each corresponding export to contain precisely those source bytes at the original paths under `out/`, in order.

The caller chooses the baseline and child IDs. Both snapshots use the same regular file paths, at most 128 files, two path components and supported loose SHA-1 objects with bodies up to 9,999 bytes. The version offsets are specific to the M92 fixture.

The host supplies the digests and enumerates files. Hashing, compression, filesystem access, packet handling, the specifications and the toolchain remain trusted. The proof covers the supplied manifests. The harness copies and checks files in a private workspace before each build. It assumes the files remain stable and uses existing shared Rattle dependencies. The candidate Git scripts run with Git absent from PATH. The oracle and inspections use Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

## Evidence

The [optimized build](build.log) passed. Ignoring the child export [failed the theorem](negative.log). Five [upstream suites](upstream.log) passed 112 tests with two filesystem-specific skips.

The [checked run](checked.log) matched 35 executables byte for byte with their verdicts. The candidate and Git histories agreed at the root (13 objects) and child (19 objects), and strict fsck passed. Both fresh indexes and all eight files per export matched Git. All 462 input hashes matched, including 454 from the public parent.

Before building, the checker refused identical hidden changes in both exports, either one-sided change, swapped exports, a reversed pair, two omissions, reordering and a truncated report. Both recovered versions built under fresh labels and matched their respective verdicts. Each rejected 27 challenges including the opposite version. The executables had distinct machine code. The [24-second demo](demo.mp4) summarizes the recorded run.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff byteedit manifestguard treesources commitsources commitreview commitedit parentedit parentbuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/parentbuild/check.sh negative
docker exec "$box" bash /rt/rattle/parentbuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|byteedit|manifestguard|treesources|commitsources|commitreview|commitedit|parentedit|parentbuild)/' evidence/parentbuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh` in the test directory.
The [check script](../../parentbuild/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
