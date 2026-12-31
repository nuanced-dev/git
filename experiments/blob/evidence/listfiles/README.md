# Milestone 27 · list staged paths

Support `--git-dir DIR ls-files -z` for an existing [bounded version 2
index](../indexfile/README.md). Emit each raw path in index order followed
by one NUL. No quoting, pathspecs, object lookup or worktree inspection.
An empty index produces zero bytes.

The [specification](../../listfiles/specs/Lib.antt) defines the output
recursively over the declared records. Prove success exactly on the
supported index language given a supplied digest and adequate space.
Prove exact output bytes and length. Reject before printing any path.

## Proof and trust boundary

The [checked implementation](../../listfiles/src/lib.rt) validates the
whole index before writing. A first pass over the records computes the
required space, at most 128 × 4,095 bytes. A second copies each name
and writes one zero byte. The theorem covers the used prefix of any
buffer with at least 524,160 bytes. The [first attempt](attempt.log)
left the separator copy length unresolved. After correcting an
[import placement error](import.log), an explicit length proof closed
that goal in the [optimized build](build.log).

Trust includes the specification, proof tools, compiler, Rust I/O and
[host](../../listfiles/cli.py), including the regular file read and
hashlib SHA-1 calculation. Assume a stable standalone Git directory.
The profile requires an existing index, a matching trailer, at most 128
ordered stage-zero 100644 entries and the extension framing from
milestone 26. Optional extension payloads remain opaque. Git can list
larger indexes and treats an absent index as empty.

## Results

The [negative control](negative.log) changed NUL to LF and failed the
output proof. After restoration the [receipt](checked.log) records the
verdict-matched executable and 38 locally rechecked package hashes.
The [differential test](../../listfiles/test.py) compared complete
stdout with Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 in a temporary
repository. All five listings matched, including an empty index, raw
names with tabs, LF and non-UTF-8 bytes, working tree changes, a cache
tree and 128 files. A bad trailer and seven structural errors with fresh
checksums produced no partial output. Tests also covered a missing
index, 129 files, a symlink and unsupported arguments.

[Upstream baseline](upstream.log) covers 15 passing tests in t3002,
t3004 and t3006 on Git itself. The [24-second recap](demo.mp4) shows
the recorded proof control and comparison results.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexfile listfiles |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/listfiles/check.sh negative
docker exec "$box" bash /rt/rattle/listfiles/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexfile|listfiles)/' evidence/listfiles/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run t3002, t3004 and
t3006 with `GIT_TEST_DEFAULT_HASH=sha1` in the test directory.
With the verdict-matched candidate beside cli.py, run
`python3 listfiles/cli.py --git-dir DIR ls-files -z` from the package parent.
The candidate reads a 20-byte supplied digest followed by the entire index.
