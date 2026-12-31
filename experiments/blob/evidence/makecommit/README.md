# Milestone 41 · create a commit with one message argument

Accept `commit-tree TREE [-p FIRST [-p SECOND]] -m MESSAGE` with explicit
lowercase SHA-1 IDs in a private standalone repository. Require a loose
tree and zero to two distinct loose commit parents in the supplied order.
Use the fixed test identity `Test <test@example.org> 1117148400 +0000`
for author and committer. Support UTF-8 arguments, no NUL or encoding
conversion, and commit bodies through 9,999 bytes. Print the new ID and
LF. Never update a ref.

Prove [message completion](../../makecommit/specs/Lib.antt) and exact
commit bytes. A probe against the pinned Git left an empty message
empty and preserved one or several trailing LFs. It appended LF after
an unterminated message, including a final CR. Compare stored bodies,
IDs and parent order against Git. Reject unsupported forms and invalid
targets. Test the exact byte limit.

## Proof and trust

With room for one extra byte, [finish](../../makecommit/src/lib.rt)
proves the three message cases for arbitrary bytes. Given bounded fields,
a completed message and a 9,999-byte output buffer, make succeeds exactly
when the specified commit fits and emits its exact bytes. The
[optimized build](build.log) passed. Substituting CR for the added LF
[failed the proof](negative.log).

The [host](../../makecommit/create.py) restricts the argument grammar,
checks UTF-8, parent distinctness and loose target types, and uses the
[commit writer](../commitwrite/README.md). It checks target frames
without traversing the graph. The CLI, packet adapter, composition,
filesystem, zlib, hashing, proof toolchain and specifications remain
trusted. The profile excludes duplicate parents even where Git would
discard one. No signing, configuration processing, multiple messages,
packed objects, identity selection or arbitrary revision expressions.

## Results

The [receipt](checked.log) records three executable copies matching their
full verdicts. All 43 package hashes matched the checkout. The
[differential test](../../makecommit/test.py) used two disposable
repositories and Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.
Ten comparisons matched on status, printed ID, stored body and ordered
parent list. Supplying the final LF explicitly preserved the ID.
Reversing two parents changed it. A 9,999-byte body succeeded and ten
excluded cases including a 10,000-byte body were refused.

The [first run](exec-path.log) reached fsck but Git could not find its
refs helper. Setting GIT_EXEC_PATH to the pinned build directory allowed
the full rerun to pass strict fsck with the merge as tip. HEAD stayed
unchanged and no refs were created. The [upstream baseline](upstream.log)
passed five t1100 tests against Git. The [24-second demo](demo.mp4)
shows selected comparisons and the proof control.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread loosewrite commits commitwrite makecommit |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/makecommit/check.sh negative
docker exec "$box" bash /rt/rattle/makecommit/check.sh
grep -E '^[0-9a-f]{64}  (blob|frames|unframe|loosepath|looseread|loosewrite|commits|commitwrite|makecommit)/' evidence/makecommit/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1100-commit-tree-options.sh` in the test directory.
The [check script](../../makecommit/check.sh) copies loosewrite/write.py
beside the commit writer. With the same sibling package layout, from
a disposable repository run
`python3 /path/to/makecommit/create.py commit-tree TREE -m MESSAGE`.
This can create a loose commit.
