# Compare proposed blobs with captured file bytes

Before installing a batch, reopen every requested present file’s proposed
loose object. Accept a supplied object exactly when the ID is canonical,
the path and supplied digest match it, and the inflated bytes are the
canonical blob frame of the captured file, bounded to 9,999 bytes.
Require absence in the proposal for a captured deletion.

Keep M59’s request and transition checks. Challenge simultaneous corruption
of the observation log and proposed index, including another valid blob,
a tree, missing or corrupt objects and empty versus absent files.
Compare successful staging with Git in private repositories.

## Proof and scope

The [kernel](../../blobguard/src/lib.rt) calls M11 and proves that success
is equivalent to the [specified path, digest and frame relation](../../blobguard/specs/Lib.antt).
The [build](build.log) passed. The [negative control](negative.log)
compared the decoded body to itself and failed the proof.

The [driver](../../blobguard/batch.py) keeps an independent map from each
requested path to bytes or absence. After M59 checks the transition, it
reads the proposed IDs from the same immutable proposal passed to install.
It reopens loose objects and checks them against the map. A captured
deletion requires no proposed entry. The check concerns the captured
snapshot. Later worktree changes can still occur.

Trust includes the initial capture and its association to paths, the
Python and Rust adapters, filesystem stability, zlib, hashlib, locking,
atomic rename, compiler and verifier. Digest computation stays outside
the theorem. Only requested files are reread. The [M57 limits](../stagebatch/README.md)
apply, including possible unreachable objects after an unsuccessful batch.

## Compatibility and challenges

The [receipt](checked.log) covers 149 source inputs and eleven tested
executables, each identical to its verdict. The [test](../../blobguard/test.py)
matched five staged listings and tree IDs against Git
dec13ab65fd1479d0d70a320aeac692fd289dcf2. The final comparison staged
an empty file and a 9,999-byte file in the same full index.

Seven substitutions passed M59 but failed before installation. The test
used an unrelated valid blob, empty blob, tree, missing object, damaged
compressed stream, deletion replaced by an empty file and an existing
file replaced by deletion. Every refusal preserved the original index.
The eight previous injection cases and the competing writer test also
passed. Git passed 58 [upstream tests](upstream.log) with six prerequisite
skips. See the [24-second demo](demo.mp4).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/blobguard/check.sh negative
docker exec "$box" bash /rt/rattle/blobguard/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard)/' evidence/blobguard/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3700-add.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3703-add-magic-pathspec.sh` in the test directory.
The [check script](../../blobguard/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This writes objects and stages files.
