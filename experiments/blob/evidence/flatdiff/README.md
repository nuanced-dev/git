# M79 · Check a diff against both flat trees

A missing unchanged file leaves the visible diff unchanged. So does swapping the ID of an added file. The [checker](../../flatdiff/src/lib.rt) catches both by decoding the two supplied Git tree bodies before accepting any proposed rows.

## Scope and trust

The [specification](../../flatdiff/specs/Lib.antt) requires exact M78 snapshots of both bodies and M77 agreement of both projections with the snapshots. The total function accepts exactly that relation and proves the length and every byte of the successful output. It omits equal IDs and writes each change as A, D or M, NUL, raw path, NUL. Each tree supports up to 128 regular 100644 files and 9,999 bytes. The caller supplies two 128-entry arrays, at least 9,999 scratch bytes, a 4,097-byte row buffer and at least 1,048,832 output bytes.

The proof starts with supplied bodies and typed proposals. The host retrieves the trees and proposes rows. The Rust packet reader, I/O, specifications and toolchain remain trusted. This check does not select revisions, verify blob existence, traverse subdirectories or detect renames.

## Evidence

The [build](build.log) passed. Removing the second tree check [broke the theorem](negative.log). Both [tested executables](checked.log) matched their verdicts. All 77 package hashes matched locally, including 69 checked against the public parent.

The [disposable repository test](../../flatdiff/test.py) matched exit status and output for seven comparisons with Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`, including raw names and two 9,999-byte bodies with 256 changes. M77 accepted both a shared omission and an ID substitution when the proposed snapshots agreed with the rows. M79 refused the omission and ten other invalid packets including that substitution, with empty stdout. All 64 [upstream tests](upstream.log) passed on Git.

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
COPYFILE_DISABLE=1 tar cf - showfile loosepath oidcodec trees rebuild stagediff revisiondiff indexentry indexheader indexrecords treediff diffcheck flatsnapshot flatdiff |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/flatdiff/check.sh negative
docker exec "$box" bash /rt/rattle/flatdiff/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|loosepath|oidcodec|trees|rebuild|stagediff|revisiondiff|indexentry|indexheader|indexrecords|treediff|diffcheck|flatsnapshot|flatdiff)/' evidence/flatdiff/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh` in the test directory.
The [check script](../../flatdiff/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This creates private test repositories and installs temporary indexes.
