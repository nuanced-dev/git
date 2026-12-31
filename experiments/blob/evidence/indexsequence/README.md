# Milestone 31 · write ordered index entries

Given up to 128 pairs of raw ID and path, emit the concatenation of
[synthetic stage-zero entries](../indexencode/README.md) in input order.
Require strictly increasing unsigned byte order on full paths, including
slashes. Accept the empty sequence. Reject duplicates, disorder and
unsupported pairs. The [contract](../../indexsequence/specs/Lib.antt)
covers exact acceptance, output bytes and length given adequate space.

This step writes the record region only. It neither sorts nor applies
Git's update rules. It does not check file/directory conflicts such as
`a` and `a/b`, object existence or platform-specific pathname policy.
Compare conflict-free sequences with Git and exercise those distinctions.

## Proof and trust

The [total encoder](../../indexsequence/src/lib.rt) first checks the
order and measures each entry with the milestone 29 writer. It then
writes the validated sequence into the exact prefix of the output
buffer. The contract requires 4,160 scratch bytes and at least 532,480
output bytes. The [optimized build](build.log) proves termination, both
directions of acceptance and the exact returned length and prefix.
Changing the comparator to permit equality [failed the proof](negative.log).

The model, checker, compiler, Rust packet decoder and I/O remain trusted.
The index header, extensions, checksum and filesystem updates are outside
the writer. In particular the example paths `a` and `a/b` are ordered
but cannot both be regular files in a checkout. This boundary matters
before building a staging command.

## Results

The [tested executable](checked.log) matched its verdict and all 36
package hashes matched local inputs. The [comparison](../../indexsequence/test.py)
used Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 in a temporary
repository. Git's `ls-files -z` paths determine the record boundary
independently of the writer. Even an empty index from `read-tree --empty`
can contain a TREE extension, which the test separates from the records.

All five regions matched, including raw names and the full 532,480 bytes
for 128 paths of 4,094 bytes each. Git sorted reversed updates and
coalesced a repeated update. The writer rejected both, plus six other
invalid sequences. The adapter rejected a truncated packet. The
[upstream baseline](upstream.log) covers 13 tests on Git itself in
t2107 and t3012. The [24-second demo](demo.mp4) shows the proof control,
capacity and remaining conflict case.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/indexsequence/check.sh negative
docker exec "$box" bash /rt/rattle/indexsequence/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence)/' evidence/indexsequence/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t2107-update-index-basic.sh` in the test
directory. Repeat with t3012-ls-files-dedup.sh. Feed the candidate
zero or more packets consisting of a raw 20-byte ID, two-byte big-endian
path length and that many path bytes. Success prints the binary record
region. Rejection exits 2 with empty stdout.
