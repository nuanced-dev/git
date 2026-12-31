# M78 · Check a flat snapshot against tree bytes

Accept exactly the ordered path and lowercase ID pairs of a canonical M6 tree body containing at most 128 regular files. Require every row and reject directories, malformed bodies, truncation and extra rows. Compare actual tree bodies and Git listings. Challenge a consistent omission that a comparison of supplied snapshots alone cannot detect.

## Scope and trust

The [checker](../../flatsnapshot/src/lib.rt) proves acceptance exactly for the [specified relation](../../flatsnapshot/specs/Lib.antt) with 128 entry slots and at least 9,999 scratch bytes. M6 checks the canonical body and ordering. M21 converts each 20-byte ID to lowercase hex. Every entry must have mode 100644 and match one supplied name and ID in order. See the [successful build](build.log) and the [failed theorem](negative.log) after bypassing ID comparison.

This standalone check starts with the supplied tree body. It does not establish which commit selected it, verify blob availability or traverse directories. The toolchain, specifications, Rust packet framing and host object retrieval remain trusted. M77 remains unchanged.

## Evidence

The [test](../../flatsnapshot/test.py) used Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` in a disposable repository. All 90 [upstream tests](upstream.log) passed. Both [tested executables](checked.log) matched their verdicts. All 72 package input hashes matched locally, including 64 checked against the public parent.

Four Git listings and bodies agreed, including an empty tree, a 255-byte name, raw names and 128 files in exactly 9,999 bytes. The checker rejected eight altered snapshots, directories, malformed bodies and oversized inputs. Removing the same unchanged file from both snapshots and the proposed rows still passed M77. Comparing the shortened snapshot with the original four-entry tree failed as required.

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
COPYFILE_DISABLE=1 tar cf - showfile loosepath oidcodec trees rebuild stagediff revisiondiff indexentry indexheader indexrecords treediff diffcheck flatsnapshot |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/flatsnapshot/check.sh negative
docker exec "$box" bash /rt/rattle/flatsnapshot/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|loosepath|oidcodec|trees|rebuild|stagediff|revisiondiff|indexentry|indexheader|indexrecords|treediff|diffcheck|flatsnapshot)/' evidence/flatsnapshot/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../flatsnapshot/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
