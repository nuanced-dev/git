# M155 · Compare successive experiments snapshots

Run from a stable private repository root with the adapters and checked binaries in the replay.

```bash
python3 /path/to/recursivediff/cli.py diff-tree -r --no-renames --name-status -z HEAD~1 HEAD
```

The [test](../../recursivediff/test.py) places two real experiments subtrees in a disposable two-commit history. Git unpacks the trees and creates the commits. The candidate runs without Git on PATH. The [24-second recap](demo.mp4) presents the [recorded comparison](checked.log) at edited timing.

| Revision | Source commit | Files |
| --- | --- | ---: |
| HEAD~1 | `85681139c748fa499b67e1d0273e31069a5d17de` | 2,336 |
| HEAD | `2154dd44cabd8ca9b85c73841a7daae99fd03c9a` | 2,349 |

Across 19 batches, all 495 output bytes matched Git. The recursive listing change added 13 files and modified two. Reversing the comparison yielded 13 deletions and two modifications. Equal snapshots emitted nothing. A separate modification with a tab, newline and non-UTF-8 byte in its name matched Git. A missing final subtree produced no partial listing.

## Proof and trust

The [kernel](../../recursivediff/src/lib.rt) checks the [batch contract](../../recursivediff/specs/Lib.antt) with a 4,097-byte scratch buffer and at least 1,048,832 output bytes. A nonempty batch starts strictly after the supplied boundary. The existing diff checker requires ordered rows projecting exactly to each supplied input slice. On acceptance it emits the specified NUL-delimited status and path records. Unchanged paths still count toward ordering. Ignoring the preceding boundary [failed verification](negative.log). Six bad boundaries or row changes were refused.

The [adapter](../../recursivediff/cli.py) trusts M154 traversal, list parsing, partitioning, boundary handoff, coverage and concatenation. The proof cannot detect an entire omitted batch. It compares recorded blob IDs without reading blob bodies. Host trust also includes stable ref observations, packet conversion, SHA-1, zlib, filesystem, specifications and toolchain. [Role regressions](../../fixedroles/test.py) remain separate.

Scope follows [M154](../recursivetree/README.md) with paths up to 4,094 bytes, regular files, no rename detection and no pathspecs. Packed object access and a proof of complete traversal remain open.

All four executables matched their verdicts and 143 source hashes matched the workspace. [Upstream Git](upstream.log) at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed 111 cases. Those suites exercise Git. The direct comparisons exercise the candidate.

## Replay

Use a disposable container prepared with [setup.sh](../../setup.sh) and [reference.sh](../../reference.sh). Run from the repository root with BOX set to the container name. The pack includes the two selected subtrees and their descendants only. On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
old=$(git rev-parse 85681139c748fa499b67e1d0273e31069a5d17de:experiments)
new=$(git rev-parse 2154dd44cabd8ca9b85c73841a7daae99fd03c9a:experiments)
test "$old" = a63b22ed16404665f01c5fb49c7b5c1249312f4c
test "$new" = d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983
pack=$(mktemp)
printf '%s\n' "$old" "$new" | git pack-objects --stdout --revs >"$pack"
cd experiments/blob
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$BOX" tar xf -
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread trees listtree oidcodec treepath largeblob loosewrite largewrite \
  showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite \
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck recursivediff |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/recursivediff/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/recursivediff/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t4000-*sh t4002-*sh t4006-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
