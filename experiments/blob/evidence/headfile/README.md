# Milestone 20 · read a file through HEAD

Given an explicit Git directory, support `show HEAD:path --` for a
[bounded relative path](../showfile/README.md). The [specification](../../headfile/specs/Lib.antt)
requires exactly the ASCII prefix `HEAD:` and a valid path. Prove
acceptance in both directions, unchanged suffix bytes and exact request
reconstruction. A later colon belongs to the filename.

Resolve [HEAD](../headref/README.md) once per invocation. Read the
committed blob without consulting the index or worktree. Emit its bytes
unchanged, or fail with empty stdout. No alternate revision grammar,
repository discovery or options.

## Proof and trust boundary

The [total parser](../../headfile/src/lib.rt) checks the five prefix
bytes and validates the remainder at depth 16. It proves success exactly
for supported requests. The result is the entire suffix, which reconstructs
the original request with the prefix. Every supported path is recovered
when supplied as a HEAD request.

The [first attempt](build.log) left the equivalence open. The
[accepted proof](second.log) states each direction separately and
adds an explicit suffix equality. The [negative control](negative.log)
changes the colon to a period and fails the proof.

The [adapter](../../headfile/cli.py) connects the parser to HEAD resolution
and the bounded commit reader. The individual kernels are proved.
The complete walk is tested. Trust includes the specifications, Rattle,
compiler, Rust drivers, Python glue and argument handling, filesystem,
SHA-1 and zlib. Assume stable loose files in a standalone SHA-1 files
repository, including bounded commit and tree bodies and a final regular
file of at most 9,999 bytes. No packed objects, linked worktrees, filters,
executable or symlink entries, or atomic snapshot across reads.

## Compatibility

The [checked run](checked.log) compared seven tested executables with
their full verdicts and matched 74 input hashes to the checkout.
The [test](../../headfile/test.py) used compiled Git
`dec13ab65fd1479d0d70a320aeac692fd289dcf2` in a temporary repository.
All nine successful reads matched both Git and the fixture byte for byte
with exit 0. Six files included this parser's 926-byte source, a binary
file with a colon and non-UTF-8 name, an empty file, depth 16 and the
9,999-byte limit. Three further reads distinguished the committed version
from staged and working copies, followed a branch advance and then read
the earlier version through detached HEAD.

Unborn HEAD and two missing paths returned empty stdout with Git exit
128 and adapter exit 2. Profile checks rejected a directory, 13 excluded
requests, five prefix NUL substitutions, a missing separator argument
and a corrupt loose blob. [Upstream t7007](upstream.log) passed all 18
checks on Git itself. [Watch the 24-second recap](demo.mp4).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar. For the upstream suite use the
[separate test helper build](../commit-codec/README.md#replay).

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread directref headref trees commits treelink commitlink showfile headfile |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/headfile/check.sh negative
docker exec "$box" bash /rt/rattle/headfile/check.sh
grep -E '^[0-9a-f]{64}  (blob|frames|unframe|loosepath|looseread|directref|headref|trees|commits|treelink|commitlink|showfile|headfile)/' evidence/headfile/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Run `GIT_TEST_DEFAULT_HASH=sha1 sh t7007-show.sh` in the compiled Git
test directory. For manual use reproduce the layout of
[check.sh](../../headfile/check.sh) with all seven tested candidates.
From their common parent run
`python3 headfile/cli.py --git-dir GIT_DIRECTORY show HEAD:experiments/blob/headfile/src/lib.rt --`.
Success emits the unchanged bytes with exit 0. Lookup failures return 2
with empty stdout.
