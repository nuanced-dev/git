# M64 · Select a first-parent ancestor

Resolve `git rev-parse --verify HEAD~N` for canonical decimal N from 0 through 31. This lets a short lookup work in longer histories. Accept exactly N+1 supplied commits starting at HEAD. Require a canonical ID, a supported M7 body under 10,000 bytes and exact first-parent linkage at every step. Validate the selected commit even at distance zero. Return only its lowercase ID and LF. The selected commit may have parents.

Reject past-root requests, incomplete or extra witnesses, malformed commits and missing objects along the prefix without partial output. Compare with pinned Git on roots, reversed merges and a detached history longer than 32. Challenge the proof by following second parents.

## Proof boundary

The [typed specification](../../ancestor/specs/Lib.antt) uses a nonempty prefix and a separate length equation. The [total kernel](../../ancestor/src/lib.rt) takes a numeric distance, tip and ID/body pairs with 9,999 scratch bytes and 41 output bytes. It checks each ID against the previous decoded first parent, requires canonical reserialization and overwrites the output on each step. Only successful calls may use that buffer. The target needs no outgoing edge. No precondition assumes valid commits or a correct chain.

The [driver](../../ancestor/history.py) parses decimal selectors, resolves M19 HEAD and reads stable loose objects through M11. M15 guides the traversal. The proof relies on the host to associate IDs with actual bodies. Filesystem state, SHA-1 computation, decompression, packet transport, Rust I/O, toolchain and Rattle rules remain trusted. Use a private SHA-1 files repository with supported commits, no replacement refs, grafts or shallow boundaries. Packed objects, general revision syntax and distances beyond 31 are outside scope. Git can resolve longer distances.

The [full optimized build](build.log) disables fallback. Changing the recursion to follow the second parent [failed the theorem](negative.log). Restoring the original source precedes the compatibility run. Pinned Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed [38 upstream t6101 checks](upstream.log) independently.

## Results

The [isolated comparison](../../ancestor/test.py) matched Git on 13 successful lookups, including both merge orders and distance 31 in a detached 36-commit history. Both implementations refused a lookup beyond the root. The candidate rejected ten malformed prefixes without output and eight out-of-profile selectors. Removing the first parent still allowed distance zero. Missing, corrupt and wrong-type targets failed.

The [run log](checked.log) records five executable comparisons against full verdicts. All 65 package input hashes matched, including 56 unchanged files checked against the public parent. The [reviewed 24-second demo](demo.mp4) presents the lookup, proof mutation and boundary results.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile rebuild frames unframe loosepath looseread commits commitlink directref headref ancestor |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/ancestor/check.sh negative
docker exec "$box" bash /rt/rattle/ancestor/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|rebuild|frames|unframe|loosepath|looseread|commits|commitlink|directref|headref|ancestor)/' evidence/ancestor/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh` in the test directory.
The [check script](../../ancestor/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This writes objects and changes private test refs.
