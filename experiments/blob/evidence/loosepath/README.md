# Milestone 10 · loose object paths

The [specification](../../loosepath/specs/Lib.antt) starts with the
40 lowercase hexadecimal bytes of a full SHA-1 object name. Insert
a slash after two bytes to produce a relative path under the object
directory. In reverse, accept only two lowercase hex digits, one slash
and 38 lowercase hex digits. Both operations preserve every digit.

This matches the split in Git's `fill_loose_path` in `object-file.c`
after Git converts the binary ID to hex. The kernel starts with text.
It does not locate the object directory, resolve abbreviated names
or touch the filesystem. A valid name need not exist.

## Proof and trust

[Demo](demo.mp4) · [Full build](build.log) · [Mutation](negative.log) ·
[Checked executable and comparisons](checked.log) · [Git t0001](upstream.log)

The [Rattle functions](../../loosepath/src/lib.rt) are total given a
41-byte path destination or 40-byte ID destination. Each returns true
exactly on its specified domain. The hex predicate allows bytes 48–57
and 97–102. On success the path is two digits, byte 47, then 38 digits.
The decoder returns the exact concatenation of the two components.
`round_trip` and `reverse` call both functions in opposite orders.
`injective` proves that equal paths imply equal input IDs. This claim
concerns the text mapping only.

Ignore output buffers on failure. The [adapter](../../loosepath/main.rs)
reads byte 0 followed by an ID or byte 1 followed by a relative path.
It writes raw bytes without LF on success. Bad selectors, missing input
and rejected values give status 2 and empty stdout. Full uppercase
names can resolve in Git. They are outside this on-disk grammar.

The proof excludes the adapter, I/O, allocation and filesystem lookup.
It assumes the specification, Rattle models and checker, compiler,
library contracts and adequate resources. This path grammar excludes
dot components and extra separators. It gives no protection against
filesystem symlinks, races or a malicious object directory.

## Review

The [negative check](../../loosepath/check.sh) removes the slash check
from the decoder. Rattle then fails both the acceptance and reconstruction
obligations. The restored optimized executable was compared byte for
byte with its verdict before testing.

The [test harness](../../loosepath/test.py) observes the new file after
each Git write, without using the codec to locate it. For each of two
object directories it checks ten blobs, a tree and a commit against
Git in both directions. A separate regular expression specifies expected
results on synthetic input. All 24 observed paths matched in both directions. All 256 directory
prefixes round-tripped and 11 malformed inputs were rejected. Testing
all 256 possible bytes at the first digit, separator and final digit
gave 768 comparisons. Only the 16 hex digits were accepted at either
digit position, and only slash at the separator. All eight package
digests matched the checkout.

The template directory path in the test log
is redacted. The video excerpts recorded results at six seconds per scene.

The upstream init suite ran against compiled Git. It passed 126 checks
including `GIT_OBJECT_DIRECTORY` and skipped five environment-specific
cases. The checkout used Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

## Replay

From `experiments/blob` in a disposable container environment prepared
with [setup.sh](../../setup.sh) and [reference.sh](../../reference.sh),
run the following commands on the host. Add `--no-xattrs` to macOS tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - loosepath | docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/loosepath/check.sh negative
docker exec "$box" bash /rt/rattle/loosepath/check.sh
grep -E '^[0-9a-f]{64}  loosepath/' evidence/loosepath/checked.log | shasum -a256 -c -
```

For upstream tests use the [separate test helper build](../commit-codec/README.md#replay)
and run `t0001-init.sh` in place of `t1100-commit-tree-options.sh`.
