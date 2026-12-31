# Milestone 23 · index version 2 header

The first step toward listing staged paths is reading the declared
entry count. Follow [Git's index format](../../../../Documentation/gitformat-index.adoc)
for the 12-byte header. Require `DIRC`, network-order version 2 and
an unsigned 32-bit count. Support every count, including zero.

The [specification](../../indexheader/specs/Lib.antt) defines the four
count bytes and their positional value independently. Prove exact
encoding and decoding, rejection of other headers and both round trips.
The input is exactly the header. The count is untrusted until a later
reader checks the records. Do not allocate based on it.

## Proof and trust boundary

The [total codec](../../indexheader/src/lib.rt) uses a 12-byte output
buffer. Decoding succeeds exactly for the specified signature, version
and length. Both compositions recover the input without assuming success.
The [full build](build.log) used O3 with fallback disabled. Changing
the emitted version to 3 [failed the proof](negative.log). The
[restored run](checked.log) matched the tested copy to its verdict and
all seven package inputs to the checkout.

We trust the specification, Rattle and compilation tools, driver and
test harness. The theorem says nothing about the records, extensions
or trailing checksum. No repository index is written by the codec.

## Compatibility

The [test](../../indexheader/test.py) used Git
`dec13ab65fd1479d0d70a320aeac692fd289dcf2` in a temporary SHA-1 repository.
Both directions agreed with the actual header and `ls-files -z` entry
counts at 0, 1, 255, 256, 257, 65,535 and 65,536. One conflicted path
counted three times. Git read real version 3 and 4 fixtures that this
profile rejected. Synthetic checks covered six additional counts up to
4,294,967,295, eight prefix changes, 12 truncations and five bad packets.

[Upstream t1600](upstream.log) ran on Git itself with 12 passes and six
expensive tests skipped. [Watch the 24-second recap](demo.mp4).

## Replay

From `experiments/blob`, prepare a disposable container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - indexheader |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/indexheader/check.sh negative
docker exec "$box" bash /rt/rattle/indexheader/check.sh
grep -E '^[0-9a-f]{64}  indexheader/' evidence/indexheader/checked.log |
  shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1600-index.sh` in its test directory.
For the binary driver, operation byte 0 takes a four-byte little-endian
test count and emits a Git header. Operation byte 1 takes a Git header
and returns the little-endian test count. Invalid inputs exit 2 with
empty stdout. Git header fields always use big-endian order.
