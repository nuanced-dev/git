# M65 · Read a file from a recent ancestor

For `show HEAD~N:path --`, accept a canonical decimal distance from 0 through 31 and an M17 path. Recover the exact numeric distance and raw path bytes, preserving every colon after the separator. Use M64 to resolve the requested ancestor and M17 to read its blob. No fallback to the worktree or index.

Check against Git across both merge orders, edited and deleted files, raw names and missing objects. Reject bad syntax before reading objects. Challenge the numeric boundary with a mutation admitting 32.

## Scope and trust

The [specification](../../ancestorfile/specs/Lib.antt) splits after the five literal bytes of `HEAD~`. One digit requires a colon next. Two digits require a nonzero tens digit and a colon after the units digit. In either case the [total parser](../../ancestorfile/src/lib.rt) proves acceptance in both directions and returns the specified number and remaining bytes. Paths have one to sixteen components of one to 255 bytes and exclude NUL, empty components, dot and dot-dot.

The [host](../../ancestorfile/cli.py) calls the checked parser, [M64](../ancestor/README.md) and [M17](../showfile/README.md). Their composition is tested. Argument handling, process communication, filesystem stability, loose-object reads, zlib, digest computation, compiler and proof infrastructure remain trusted. Use private standalone SHA-1 repositories with supported commits, trees and regular blobs up to 9,999 body bytes. Packed objects, shallow or rewritten history, directory display and general revision expressions remain outside scope. Git accepts some excluded syntax.

The [optimized build](build.log) has fallback disabled. Admitting distance 32 [failed the theorem](negative.log). The check restores the parser before running the differential suite. Pinned Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` independently passed [56 upstream checks](upstream.log) across t7007 and t6101.

## Results

The [disposable repository test](../../ancestorfile/test.py) matched Git on seven file reads, including both merge orders, an empty file deleted after the root, binary content under a non-UTF-8 name containing colons, and this parser’s source. Three missing paths or ancestors matched Git’s exit 128 and empty stdout. A corrupt historical blob failed even with a readable worktree copy.

The parser preserved raw paths at all 32 distances and rejected 17 malformed or excluded inputs. The [run log](checked.log) records eight executable comparisons against full verdicts. All 86 package input hashes matched, including 78 files checked against the public parent. The [reviewed 24-second demo](demo.mp4) covers merge order, path splitting, the distance limit and failure behavior.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile rebuild frames unframe loosepath looseread commits commitlink directref headref ancestor trees treelink ancestorfile |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/ancestorfile/check.sh negative
docker exec "$box" bash /rt/rattle/ancestorfile/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|rebuild|frames|unframe|loosepath|looseread|commits|commitlink|directref|headref|ancestor|trees|treelink|ancestorfile)/' evidence/ancestorfile/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t7007-show.sh` and
`GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh` in the test directory.
The [check script](../../ancestorfile/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This writes objects and changes private test refs.
