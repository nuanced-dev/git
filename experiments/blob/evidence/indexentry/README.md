# Milestone 24 · one version 2 index entry

Parse the first SHA-1 record after the [index header](../indexheader/README.md)
or a previous record. Return exactly its 20-byte ID, raw relative path
and untouched remainder. Leave stat data opaque except for mode 100644.
Accept stage zero without assume-valid or extended flags and explicit
lengths 1–4094. Use the [bounded path language](../showfile/README.md)
and additionally exclude the exact component `.git`.

The [specification](../../indexentry/specs/Lib.antt) follows the
[index format](../../../../Documentation/gitformat-index.adoc).
Require one to eight zero bytes after the path so that the entire
record is eight-byte aligned. Prove acceptance in both directions and
strict progress even if arbitrary bytes follow the entry.

## Proof and trust boundary

The [total parser](../../indexentry/src/lib.rt) accepts exactly the
specified prefixes. A successful result gives the ID at offset 40,
the path at offset 62 and the exact remaining slice after padding.
The proof also establishes that the ID has 20 bytes and that the
remaining slice is strictly shorter than the input. All high flag bits
and the length sentinel are excluded by requiring the whole flags word
to be less than 4095.

The [full build](build.log) checked the O3 executable with fallback
disabled. The [negative control](negative.log) changed the low mode byte
from 164 to 165 and broke the acceptance proof.

The specification, Rattle and compilation tools, binary driver and
test harness remain trusted. Parsing a prefix does not validate the index
header, ordering, extensions, checksum, object existence or checkout
safety. Component checks are byte-exact and do not model filesystem
aliases. The parser does not access the filesystem.

## Compatibility

The [checked run](checked.log) matched the tested executable to its
verdict and 17 input hashes to the checkout. The [test](../../indexentry/test.py)
used compiled Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` in a temporary
SHA-1 repository. All 11 entries matched `ls-files --stage -z` for IDs
and paths, including a nested non-UTF-8 name with a tab and newline.
All eight padding lengths occurred. Every suffix matched the original
index at the independently calculated next offset.

The parser rejected real executable and stage-two records outside the
profile. A synthetic 4,094-byte path preserved an arbitrary binary
suffix. The length sentinel, 72 truncations, eight padding changes,
five flag combinations and 12 invalid or excluded paths were rejected.
[Upstream t3004](upstream.log) passed all six tests on Git itself.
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
COPYFILE_DISABLE=1 tar cf - showfile indexentry |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/indexentry/check.sh negative
docker exec "$box" bash /rt/rattle/indexentry/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry)/' evidence/indexentry/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3004-ls-files-basic.sh` in the test directory.
The driver reads stdin beginning at the entry. It writes the raw ID,
path, one NUL and the unconsumed suffix. Rejection exits 2 with empty
stdout.
