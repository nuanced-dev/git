# M164 · Check staged objects before writing trees

Run `python3 /path/to/presenttree/cli.py write-tree` from a stable private repository with the checked tools. The command checks for each staged loose object before writing any trees. On success it prints the root tree ID and leaves the index unchanged. [M163](../bigtree/README.md) still supports explicit `--missing-ok`.

## Proof and trust

The [specification](../../presenttree/specs/Lib.antt) accepts batches of up to 128 pairs. Every ID must be 40 lowercase hexadecimal bytes and its reported path must equal the two-character fanout directory, slash and remaining 38 characters. The [kernel](../../presenttree/src/lib.rt) proves this equivalence with 41 bytes of scratch space. Removing the comparison [failed verification](negative.log).

The [host](../../presenttree/cli.py) obtains the staged rows from M157, checks for ordinary loose files with lstat and supplies zero bytes for absent or unsupported paths. It handles coverage, packet construction, directory grouping, recursion and child IDs. M163 checks directory serialization. We trust filesystem observations, stable inputs, hashing, compression, the build and proof tools and the specifications. A regular file at the expected location can still contain invalid bytes. Packed objects, alternates, concurrent changes and cache-tree updates are outside this profile. The M157 index limits and M163 directory limits apply. [M140 regressions](../../fixedroles/test.py) are unchanged.

## Comparison

The [test](../../presenttree/test.py) uses the public experiments snapshot and the same snapshot with M160 source staged. Candidate and pinned Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 start with identical indexes in separate stores containing only the staged blobs. The test compares the root, recursive listing and every decompressed tree frame and ID. The [edited recap](demo.mp4) presents the [test output](checked.log).

The [first run](first.log) includes the combined build and a failed test assumption. Git can leave tree objects after refusing a missing blob. Running Git in the candidate store invalidated the empty-tree precondition. The corrected test isolates that failure in a separate copy and reuses the same verdict-checked binaries. Both programs must return 128 with no root on stdout. Git Verified also requires a regular file and refuses a symlink to the saved blob. Its earlier availability check avoids writing partial trees on this failure.

## Results

Both root IDs, every tree frame and both recursive listings matched Git. The candidate preserved both indexes byte for byte.

| Snapshot | Paths | Trees | Root ID |
| --- | ---: | ---: | --- |
| Original | 2,349 | 714 | `d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983` |
| Added M160 source | 2,350 | 716 | `d03f27217530b3b5cc6cc5c51ce13a7cf3ed8b0d` |

With the final staged object missing, both commands returned 128 and printed no ID. Git left 712 and 714 trees respectively. Git Verified left zero in each store. The empty tree matched. The candidate rejected a wrong path, bad separator, uppercase ID, oversized batch and truncated packet.

All 14 executables matched their verdicts across both runs. The 233 source hash checks passed, along with 41 [upstream Git tests](upstream.log).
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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/presenttree/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/presenttree/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t0090-*sh t0093-*sh t1010-*sh t1012-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
