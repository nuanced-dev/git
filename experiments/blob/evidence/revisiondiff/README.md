# M75 · Compare a literal path across commits

Compare one regular path from `HEAD~N` to HEAD with renames disabled. For equal IDs or two missing entries emit nothing. Otherwise emit A, D or M followed by NUL, the original path bytes and NUL. Validate both optional 40-byte slots and the bounded relative path. Require the exact output capacity.

Check Git name-status bytes on independent committed snapshots including a merge, nested non-UTF-8 names and later index and worktree edits. Refuse corrupt inputs and unsupported traversal without partial output.

## Scope and trust

The [renderer](../../revisiondiff/src/lib.rt) proves exact acceptance for the [specified slots and path](../../revisiondiff/specs/Lib.antt), M48 classification, a zero code exactly for equal valid slots, and exact bytes for every changed row. The Rust adapter emits the buffer only for a nonzero code. A slot is empty or 40 bytes. The host obtains canonical IDs through checked loose tree listings.

The [first build](build.log) missed a list constructor import. After fixing it, the [proof attempt](fixed.log) left clean suppression unresolved. The [successful build](equal.log) uses an explicit byte equality check. Replacing NUL with LF [breaks the proof](negative.log).

The [host](../../revisiondiff/diff.py) resolves both endpoints separately. Assume stable private SHA-1 loose objects and HEAD, no grafts or replacements, and M64 distances from 0 through 31. Queries cover one root-relative regular file or absent path with at most 16 components and 4,094 bytes. Directory queries, other modes and renames are outside scope. Trust includes Python orchestration and lookup, filesystem access, zlib, hashlib, Rust framing and the Rattle toolchain and specifications.

## Evidence

The [test](../../revisiondiff/test.py) uses Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` in a disposable repository. The [upstream suites](upstream.log) passed 102 tests.

The [checked run](checked.log) matched all seven tested executables to their verdicts. All 95 package input hashes matched locally, including 86 checked against the public parent. Seven comparisons on a merge and one on detached HEAD agreed with Git byte for byte. They covered additions, deletions, modifications, unchanged IDs and paths missing from both commits. Staged and unstaged edits remained intact.

A request past the root returned 128 in both implementations. The candidate refused unsupported queries and damaged reads without output. The renderer handled a 4,094-byte path and rejected six malformed inputs.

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
COPYFILE_DISABLE=1 tar cf - showfile frames unframe loosepath looseread oidcodec trees commits commitlink listtree directref headref rebuild ancestor stagediff revisiondiff |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/revisiondiff/check.sh negative
docker exec "$box" bash /rt/rattle/revisiondiff/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|frames|unframe|loosepath|looseread|oidcodec|trees|commits|commitlink|listtree|directref|headref|rebuild|ancestor|stagediff|revisiondiff)/' evidence/revisiondiff/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh` in the test directory.
The [check script](../../revisiondiff/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This creates private test repositories and installs temporary indexes.
