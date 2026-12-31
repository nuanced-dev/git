# Milestone 45 · initialize a private repository

Create a fresh child directory under a trusted private parent. Use the
[short branch profile](../directref/README.md) and write the exact
symbolic HEAD and fixed configuration for a non-bare SHA-1 files
repository with file modes enabled and reflogs disabled. Prove the
[byte specification](../../initrepo/specs/Lib.antt) and recovery of
the original name through the symbolic HEAD decoder.

Compare the initial files and directory structure with a template-free
Git initialization followed by disabling reflogs. Verify Git discovery,
status, symbolic resolution and fsck. Refuse invalid names and existing
destinations, including symlinks. No template processing, reinitialization,
environment configuration or shared repositories.

## Proof and trust

With exact output buffers the [kernel](../../initrepo/src/lib.rt)
proves branch acceptance, the 17 fixed HEAD bytes plus the raw name,
the 93 configuration bytes and recovery through the
[symbolic decoder](../headref/README.md). The [initial proof](initial.log)
left two recovery obligations open. Explicit list slicing lemmas
[closed both](../../initrepo/proofs/Lib.antt) in the [optimized build](build.log).
Changing the heads namespace to headz [failed the proof](negative.log).

The [host](../../initrepo/init.py) validates the destination, requests
the bytes before creating anything, and exclusively creates one private
child under a trusted stable parent. It creates the object and ref
directories and writes config and HEAD with exclusive opens. Trust the
CLI, host, POSIX filesystem, toolchain and specifications. Assume no
interference inside the new directory. A disk error can leave a partial
directory. Crash durability and rollback are outside scope.

## Results

The [checked run](checked.log) matched the executable to its full
verdict byte for byte and all 27 package input hashes to the checkout.
The [test](../../initrepo/test.py) used Git at
`dec13ab65fd1479d0d70a320aeac692fd289dcf2` with an empty template and
explicit SHA-1, followed by `git config core.logAllRefUpdates false`.
All four initial directory layouts and file contents matched before
inspection. All 20 Git command comparisons matched on stdout and
successful exit. Nine unsupported branch names created nothing.
Existing paths and symlinks were refused. Two simultaneous initializers
produced one winner. The [upstream t0001 baseline](upstream.log)
recorded 126 passes and five skips. See the [24-second demo](demo.mp4).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath directref headref initrepo |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/initrepo/check.sh negative
docker exec "$box" bash /rt/rattle/initrepo/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|directref|headref|initrepo)/' evidence/initrepo/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t0001-init.sh` in the test directory.
The [check script](../../initrepo/check.sh) runs all tests in temporary
directories. With the verdict-matched candidate beside init.py, run
`python3 /path/to/initrepo/init.py init -b main fresh` under a trusted
private scratch directory. The child name must be unused.
