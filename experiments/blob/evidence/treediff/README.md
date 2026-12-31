# M76 · Compare two committed trees

For `diff --name-status -z --no-renames HEAD~N HEAD`, check up to 256 rows in strictly increasing path order. Each row carries optional old and new IDs and a proposed status byte. Require the status to agree with the IDs, suppress clean rows and emit the exact ordered concatenation of changed records. Reject the entire list for any invalid row.

Compare Git on disposable histories including a merge, a detached tip, raw names, unchanged files, additions and deletions. Keep index and worktree edits out of the comparison. Refuse late corruption without partial output.

## Scope and trust

The [renderer](../../treediff/src/lib.rt) proves acceptance exactly for the [specified list](../../treediff/specs/Lib.antt), and proves the output length and bytes given a 4,097-byte scratch buffer and at least 1,048,832 output bytes. It validates status proposals with M75, checks unsigned byte ordering and writes only after the entire list passes. See the [successful build](build.log) and the [negative control](negative.log) that removes the status comparison.

The [host](../../treediff/diff.py) resolves HEAD twice, walks both trees using M22 and M51, checks loose blob targets and merges the two path streams via M52. Python associates paths with IDs and proposes status bytes. The proof starts at supplied rows. Traversal completeness, ID association, filesystem access, digest computation, compression, Rust framing, the Rattle toolchain and specifications remain trusted.

Use stable private SHA-1 loose repositories, no grafts or replacements, canonical first-parent distances 0 through 31, at most 128 tree visits and 128 regular files per side. M75 path bounds and the 9,999-byte object body cap apply. Missing blobs fail even when Git can compare their IDs alone.

## Evidence

The [test](../../treediff/test.py) uses Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` in a disposable repository. The [upstream suites](upstream.log) passed 102 tests.

The [checked run](checked.log) matched all nine tested executables to their verdicts. All 143 package input hashes matched locally, including 134 checked against the public parent. Four reports matched Git byte for byte across mixed changes, identical trees, an empty base and detached HEAD. Replacing a file with a directory produced the expected deletion and addition. Later edits remained intact.

A missing or damaged final blob caused a failure with empty stdout. Both implementations returned 128 past the root. The renderer produced 1,048,832 expected bytes for 256 maximum-length paths and rejected nine invalid lists.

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
COPYFILE_DISABLE=1 tar cf - showfile frames unframe loosepath looseread oidcodec trees commits commitlink listtree directref headref rebuild ancestor stagediff revisiondiff indexentry indexheader indexrecords indexencode indexsequence indexpaths trackedpaths treefiles treediff |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/treediff/check.sh negative
docker exec "$box" bash /rt/rattle/treediff/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|frames|unframe|loosepath|looseread|oidcodec|trees|commits|commitlink|listtree|directref|headref|rebuild|ancestor|stagediff|revisiondiff|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|trackedpaths|treefiles|treediff)/' evidence/treediff/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh` in the test directory.
The [check script](../../treediff/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This creates private test repositories and installs temporary indexes.
