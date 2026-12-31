# Milestone 32 · file and directory conflicts

Require the [ordered index profile](../indexsequence/README.md) and
exclude every pair in which one path is the other followed by a slash
and more components. Check both directions across every pair, including
non-neighbors. On success preserve the exact record region. The
[specification](../../indexpaths/specs/Lib.antt) uses raw path bytes.

The ordered snapshot `a`, `a.c`, `a/b` passes an adjacent-only test.
It cannot describe three regular files in one checkout. Compare snapshot
acceptance with Git's add-without-replacement behavior and test valid
siblings, byte prefixes, distant conflicts and the 128-entry boundary.

## Proof and trust

The [total encoder](../../indexpaths/src/lib.rt) checks the milestone 31
result and then compares each path with every later path. Only a slash
immediately after a matching prefix creates a component boundary. A
shared byte prefix in `a` and `aa` or `a/b` and `a/bb` is harmless.
There are at most 8,128 pairs in 128 entries. The
[optimized build](build.log) proves both directions of acceptance and
exact successful bytes and length with 4,160 scratch bytes and at least
532,480 output bytes. Removing the recursive tail check
[failed the proof](negative.log).

On conflict the internal buffer may already contain records. The
returned length is zero and the adapter emits nothing. Trust includes
the specification, proof tools, compiler, packet adapter and I/O.
Object existence, symlink resolution, case folding and filesystem
normalization remain outside this byte-level contract.

## Results

The [receipt](checked.log) identifies the verdict-matched executable
and 41 locally rechecked package inputs. The [differential tests](../../indexpaths/test.py)
used Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 in a temporary
repository. Five baseline regions and a sibling case matched byte for
byte. Eight invalid sequences and one truncated packet were rejected.

In five conflicts, including a non-UTF-8 component and a gap of 126
other entries, Git's `update-index --add --cacheinfo` exited 128 and
left the index unchanged. The writer rejected the requested snapshot
with exit 2. Git's `--index-info` instead replaced the conflicting file.
These commands have different update semantics.

The [upstream baseline](upstream.log) covers 13 passing tests on Git
itself, including t0093's non-adjacent submodule case. This writer only
supports regular files. The [24-second demo](demo.mp4) shows the
counterexample, proof control and comparisons.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/indexpaths/check.sh negative
docker exec "$box" bash /rt/rattle/indexpaths/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths)/' evidence/indexpaths/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t2107-update-index-basic.sh` in the test
directory. Repeat with t0093-verify-cache-df-gap.sh. Feed the candidate
zero or more packets consisting of a raw 20-byte ID, two-byte big-endian
path length and that many path bytes. Success prints the binary record
region. Rejection exits 2 with empty stdout.
