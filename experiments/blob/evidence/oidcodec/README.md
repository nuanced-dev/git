# Milestone 21 · binary and text object IDs

Tree entries store 20 raw bytes. Git's full SHA-1 listings print 40
lowercase hexadecimal characters. Convert each byte in order, high
digit first, retaining leading zeros. Reject wrong lengths and all
noncanonical characters, including uppercase and line endings.

The [specification](../../oidcodec/specs/Lib.antt) defines both conversions
and reuses the [loose path](../loosepath/README.md) ID language.
Prove success exactly on each domain, exact bytes and both round trips.
All bit patterns are data, including zero. No object existence, digest
computation or hash security property is involved.

## Proof and trust boundary

The [total functions](../../oidcodec/src/lib.rt) require a 40-byte
destination for encoding or 20 bytes for decoding. The recursive
contracts establish exact forward and inverse bytes on success.
The recovery functions compose the executable conversions in each
direction without assuming that the other conversion succeeds.
[Full build](build.log) and [restored run](checked.log) cover the O3
binary with fallback disabled. The [negative control](negative.log)
shifted the ASCII letters by one and failed the digit proof.

The model, proof tools, compiler, CLI and test harness remain trusted.
This is a standalone codec for use in tree listings. Earlier readers
still use their original host conversions.

## Compatibility

The [test](../../oidcodec/test.py) uses compiled Git
`dec13ab65fd1479d0d70a320aeac692fd289dcf2` in a temporary repository.
The tested copy matched the verdict and 13 input hashes matched the
checkout. Both directions matched `cat-file tree` and `ls-tree -z`
for three Git-created entries and 15 synthetic entries spanning every
byte value. Synthetic references need not resolve. Git stored those
tree bytes with `hash-object --literally`.

The codec rejected 40 character substitutions, eight wrong lengths
and four other invalid requests. Git resolved the uppercase spelling
that this canonical decoder rejected. [Upstream t3104](upstream.log)
passed all 20 checks on Git itself. [Watch the 24-second recap](demo.mp4).

## Replay

From `experiments/blob`, use a disposable Linux container prepared with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/oidcodec/check.sh negative
docker exec "$box" bash /rt/rattle/oidcodec/check.sh
grep -E '^[0-9a-f]{64}  (loosepath|oidcodec)/' evidence/oidcodec/checked.log |
  shasum -a256 -c -
```

Use the [separate test helper build](../commit-codec/README.md#replay)
and run `GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh` in its
test directory. The candidate reads one operation byte (0 to encode,
1 to decode) followed by the input on stdin. It emits the result without
LF or exits 2 with empty stdout on rejection.
