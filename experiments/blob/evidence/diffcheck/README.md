# M77 · Check both sides of a tree comparison

Require the ordered projection of every present path and ID in the proposed rows to equal the supplied old and new snapshots respectively. Forbid rows absent on both sides. Check unchanged entries before suppressing them. Bound each source to 128 entries. Require exact M76 report bytes and length for every accepted proposal.

Compare Git on disposable histories and challenge the association independently of classification. A dropped unchanged file, a substituted ID preserving status or a phantom clean row must fail with empty output.

## Scope and trust

The [specification](../../diffcheck/specs/Lib.antt) projects the diff rows into two lists of path and ID pairs. The [checker](../../diffcheck/src/lib.rt) proves that each list exactly equals the corresponding supplied snapshot on success. It rejects empty pairs and requires M76 ordering, status validation and bounds. With 4,097 bytes of scratch and at least 1,048,832 output bytes, it proves exact acceptance, output length and report bytes. See the [successful build](build.log) and the [failed theorem](negative.log) after skipping ID equality.

The [host](../../diffcheck/diff.py) serializes each snapshot before merging path streams. A wrong merge or association can now be detected against those snapshots. If the traversal itself omits a file from both the snapshot and the proposed rows, this comparison cannot detect it. The proof starts at typed inputs. Trust includes snapshot collection, Rust framing, filesystem access, digest computation, zlib, the Rattle toolchain and specifications. The [M76 repository limits](../treediff/README.md) apply.

## Evidence

The [test](../../diffcheck/test.py) uses Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` in a disposable repository. All 102 [upstream tests](upstream.log) passed.

In the [checked run](checked.log), all nine executables matched their verdicts. All 148 package input hashes matched locally, including 139 checked against the public parent. Four complete reports matched Git byte for byte. Missing or damaged final blobs produced no partial output.

Using snapshots from Git, the checker rejected 13 alterations including an ID swap that preserved the modified status and a dropped unchanged row. It accepted empty snapshots and a combined 256 maximum-length paths. It refused a source with 129 entries.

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
COPYFILE_DISABLE=1 tar cf - showfile frames unframe loosepath looseread oidcodec trees commits commitlink listtree directref headref rebuild ancestor stagediff revisiondiff indexentry indexheader indexrecords indexencode indexsequence indexpaths trackedpaths treefiles treediff diffcheck |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/diffcheck/check.sh negative
docker exec "$box" bash /rt/rattle/diffcheck/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|frames|unframe|loosepath|looseread|oidcodec|trees|commits|commitlink|listtree|directref|headref|rebuild|ancestor|stagediff|revisiondiff|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|trackedpaths|treefiles|treediff|diffcheck)/' evidence/diffcheck/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh` in the test directory.
The [check script](../../diffcheck/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This creates private test repositories and installs temporary indexes.
