# M90 · Check every commit on the first-parent path

A proposed history can follow valid parent links while changing which commit a link points to. The [fixture](../../chaincheck/test.py) changes the parent in the middle body of a three-commit prefix. The M64 kernel accepts the resulting sequence of supplied pairs. The [new checker](../../chaincheck/src/lib.rt) compares each body with the decoded payload of its loose object and rejects the substitution.

## Scope and trust

For a supplied tip, distance and typed lists, success is equivalent to the [specified relation](../../chaincheck/specs/Lib.antt). M64 requires exactly N + 1 decoded commits connected by first-parent IDs, for N from 0 to 31. The new recursion consumes one frame per pair, checks the fanout path and supplied digest against the ID, requires a commit frame and compares every body byte. Both lists must end together. The successful result is the selected 40-byte ID and LF. The caller supplies 41 output bytes. Internal scratch arrays use 9,999, 41, 10,009 and 10,011 bytes.

The [driver](../../chaincheck/history.py) resolves a canonical HEAD~N selector in a stable, standalone SHA-1 repository with loose refs and objects. It uses separate checked executables to resolve HEAD and collect the prefix. The proof starts with a supplied tip. It trusts the driver to read the requested repository and compute SHA-1 over each complete inflated frame. A stale or fabricated digest can defeat that association, as demonstrated in [M88](../commitdiff/README.md). Inflation, framing, filesystem access, specifications and toolchain remain trusted. No replacements, grafts or shallow boundaries. The M7 commit profile and 9,999-byte body limit apply.

## Evidence

The [initial build](initial.log) caught the wrong argument types in the termination measure. The corrected measure decreases with the number of remaining pairs. The [build](build.log) passed and removing the body comparison [failed the proof](negative.log).

Pinned Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed 460 [upstream tests](upstream.log). Git marks two t1006 tests of `--batch-check` with `%(rest)` as known breakages.

The [checked run](checked.log) matched all six executables to their verdicts. All 71 package hashes matched locally and 62 matched the public parent. Thirteen lookups matched Git on attached and detached histories through distance 31, including both merge orders. Both implementations rejected a request past the root. The candidate rejected ten malformed prefixes, two altered bodies, five faulty frame records, eight unsupported selectors and missing, corrupt or wrong-type objects. A shorter prefix remained readable.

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
COPYFILE_DISABLE=1 tar cf - loosepath frames unframe looseread commits commitlink showfile rebuild directref headref ancestor chaincheck |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/chaincheck/check.sh negative
docker exec "$box" bash /rt/rattle/chaincheck/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|frames|unframe|looseread|commits|commitlink|showfile|rebuild|directref|headref|ancestor|chaincheck)/' evidence/chaincheck/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1006-cat-file.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh` in the test directory.
The [check script](../../chaincheck/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
