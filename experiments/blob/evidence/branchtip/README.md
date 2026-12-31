# M105 · Which branch owns this tip?

[Watch the 24-second test recap](demo.mp4) · [Specification](../../branchtip/specs/Lib.antt) · [Kernel](../../branchtip/src/lib.rt) · [Proof](../../branchtip/proofs/Lib.antt)

The checker accepts exactly when the supplied HEAD is symbolic and names the expected short branch, and the supplied direct branch line contains the expected ID. M19 requires `ref: refs/heads/`, a name matching `[a-z][a-z0-9-]{0,62}` and LF. M18 requires 40 lowercase hexadecimal digits and LF.

[tip.py](../../branchtip/tip.py) reads HEAD and the requested leaf through directory descriptors in a stable standalone SHA-1 files repository. The caller chooses the expected name and ID. File selection, stability across reads, packet construction, Rust I/O and the toolchain remain trusted. Packed refs, symbolic chains, concurrent writers and linked worktrees are outside this profile. This checks reference bytes only. Object existence, type and contents require separate checks.

## Results

The [build](build.log) passed. Removing the branch comparison [failed the proof](negative.log). The restored executable matched its verdict byte for byte. The [checked run](checked.log) records 28 matching local input hashes and the tool and output hashes.

The [disposable fixture](../../branchtip/test.py) matched Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` on four attached observations using symbolic-ref and rev-parse. Switching from main to review-2 while retaining the same ID failed the main check. Stale, detached, unborn, malformed, missing and symlink cases failed as expected, as did seven unsupported names and all 107 strict prefixes of a valid packet. Git passed [all 27 t1401 tests](upstream.log).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath directref headref looseread branchtip |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/branchtip/check.sh negative
docker exec "$box" bash /rt/rattle/branchtip/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|directref|headref|looseread|branchtip)/' evidence/branchtip/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh` in the test directory.
The [check script](../../branchtip/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
