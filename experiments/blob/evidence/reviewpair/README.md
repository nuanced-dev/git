# M94 · Check two complete exports against one review

The [fixture](../../reviewpair/test.py) rebuilds both versions of the [M92 package](../../reviewbuild). The reviewed report allows exactly two modifications in order, `specs/Lib.antt` and `src/lib.rt`. The key challenge adds a newline to `main.rs` in both the proposed newer source manifest and its export. Those bytes agree within that version. Detecting the hidden edit requires comparing versions.

## Scope and trust

The [total predicate](../../reviewpair/src/lib.rt) accepts exactly the [specified relation](../../reviewpair/specs/Lib.antt). M72 checks the older listing and export against its source manifest. M92 checks the newer listing and export, protocol byte 2 and the fixed two-path report. M93 compares the same source manifests byte for byte and requires exactly the same report. Every listed modification must be real and every other file must be unchanged.

The check covers matching ordered path sets with up to 128 regular files and 9,999 bytes per file. It verifies which paths changed. It does not constrain the meaning of edits inside those two files or detect identical edits applied to both versions. The modification report is symmetric, so the caller supplies revision order. The proof starts at the typed manifests, listings, report and version. Python retrieves and associates them with commits, invokes M91 separately, coordinates the builds and compares the results. Filesystem operations, hashing, compression, packet parsing, specifications and the toolchain remain trusted.

Both repositories and indexes are disposable. The fixture uses an existing Rattle workspace with installed dependencies and fresh package labels. The candidate scripts have no Git on PATH. The independent repository and inspections use Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

## Evidence

The [optimized build](build.log) passed. Removing the manifest comparison [failed the theorem](negative.log). Git passed 112 [upstream tests](upstream.log) with two filesystem-specific skips.

The [checked run](checked.log) matched 35 tested executables to their verdicts. All 423 package input hashes matched locally, including 415 dependencies checked against the public parent. Git agreed on the root and child graphs of 13 and 19 objects, the two-file change report, both indexes and all eight files in each export. Strict fsck passed.

Both fresh builds matched their own verdicts, rejected 27 challenges each and had distinct machine code. The single-export checker accepted the altered `main.rs` together with its matching manifest. The paired checker rejected that input, an unreported edit to the older manifest and export, and a report expanded to include a third file. It also rejected 11 cases involving unchanged revisions, the wrong version, malformed reports or invalid exports.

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
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild ancestor readancestor reviewbuild treesnapshot subtreecheck treedirs dircheck rootcheck twolevel stagediff revisiondiff treediff diffcheck leveldiff commitdiff chaincheck historydiff chaindiff manifestdiff reviewpair |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/reviewpair/check.sh negative
docker exec "$box" bash /rt/rattle/reviewpair/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild|ancestor|readancestor|reviewbuild|treesnapshot|subtreecheck|treedirs|dircheck|rootcheck|twolevel|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commitdiff|chaincheck|historydiff|chaindiff|manifestdiff|reviewpair)/' evidence/reviewpair/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh` in the test directory.
The [check script](../../reviewpair/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
