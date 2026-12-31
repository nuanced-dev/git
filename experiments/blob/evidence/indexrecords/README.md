# Milestone 25 · validate the declared index records

Combine the [version 2 header](../indexheader/README.md) and
[stage-zero entry parser](../indexentry/README.md) for up to 128 entries.
Require strict unsigned byte order on whole paths. Slash is an ordinary
byte. Duplicate paths are invalid within this single-stage profile.

Prove success exactly for the [supported prefix](../../indexrecords/specs/Lib.antt),
recover the declared count and preserve the exact suffix after that many
entries. A count that is too low can leave another record in the suffix.
Only a later check of extensions and the trailer can rule that out.

## Proof and trust boundary

The [total parser](../../indexrecords/src/lib.rt) checks version and
count before traversal. Each step consumes one validated entry and
compares its complete path with the preceding path. The initial empty
path precedes all permitted names. Recursion decreases the count.
The [full build](build.log) checked both directions of acceptance and
the exact suffix. Reversing the comparison [failed the proof](negative.log).

Trust includes the specifications, Rattle, compilation tools, binary
driver and test harness. The 128-entry bound limits recursion. It does
not limit the size of the unparsed suffix. This prefix check does not
validate extensions, checksums, file/directory conflicts, object
existence or checkout safety.

## Compatibility

The [restored run](checked.log) matched the tested executable to the O3
verdict and all 26 package hashes to the checkout. The [test](../../indexrecords/test.py)
used compiled Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` in a
temporary SHA-1 repository. Five snapshots matched the counts from
`ls-files -z` and the suffixes at independently calculated offsets.
After `write-tree`, the nine records still occupied 624 bytes while
the remaining bytes grew from 34 to 79. Git accepted a 129-entry
index beyond this profile.

Cases included prefix names, slash order, high bytes, tabs, newlines,
a missing final byte, arbitrary suffixes, short declarations, seven
duplicate or descending sequences and seven malformed inputs.
[Upstream t3004 and t3006](upstream.log) passed all nine tests on Git.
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
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/indexrecords/check.sh negative
docker exec "$box" bash /rt/rattle/indexrecords/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords)/' evidence/indexrecords/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3004-ls-files-basic.sh` in the test directory.
Repeat with `t3006-ls-files-long.sh`. The driver takes bytes starting
at the index header. It emits the four-byte big-endian count followed
by the unconsumed bytes. Rejection exits 2 with empty stdout.
