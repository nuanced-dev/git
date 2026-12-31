# Milestone 17 · read a file at a commit

Given a full lowercase SHA-1 commit ID and a raw relative path, emit
the blob bytes unchanged, including empty or binary content. Fail with
empty stdout on unsupported inputs, absent links or a non-blob endpoint.

The [path language](../../showfile/specs/Lib.antt) permits one to sixteen
slash-separated names of 1–255 bytes. Reject NUL, empty names, dot and
dot-dot. Match raw bytes without normalization. Prove full validation
and exact component extraction with reconstruction. Use the existing
[commit](../commitlink/README.md) and [tree](../treelink/README.md)
kernels for a read-only walk through [loose objects](../looseread/README.md).

## Proof and review

[The kernel](../../showfile/src/lib.rt) proves that validation succeeds
exactly for the specified language at the given depth. Its total splitter
returns the specified prefix and remainder and proves their concatenation
is the original input. The scan stops at slash or 256 bytes, so any name
that reaches the scan limit fails validation. The driver uses depth 16
and emits length-prefixed names only after validating the entire path.

The [initial attempt](build.log) needed an explicit reconstruction lemma.
After an [import placement error](second.log), the [accepted proof](accepted.log)
uses the list identity for take and drop. The [negative control](negative.log)
changes the slash check to dot and fails the validation theorem.

The [host](../../showfile/show.py) starts at the commit's tree, follows
exact names, requires intermediate trees and returns only a final blob.
The walk is tested end to end. The proofs cover individual kernels.
We trust their specifications and tools, the Rust drivers, Python glue,
packet and argument conversion, filesystem, zlib and SHA-1 computation.
Assume stable files under a trusted object directory. No packs, refs,
replacements, filters, checkout or general revision parsing.

## Compatibility and counterexample

The [first comparison](ambiguous.log) found an argument parsing difference.
In the test worktree a 255-byte top-level name yields a 296-byte revision
argument including the ID and colon. Without a separator, Git also checks
whether this is a working-tree filename. The stat fails and Git exits 128.
The [test](../../showfile/test.py) preserves this case on the Linux fixture
and uses `git show COMMIT:PATH --` plus `git cat-file blob COMMIT:PATH`
as explicit object reads. Our interface takes the ID and path separately.
It does not emulate Git's argument disambiguation.

The [checked run](checked.log) matched all four tested executables to
their O3 verdicts and all 55 package hashes to the checkout. Compiled Git
at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` and the reader returned
identical bytes and exit 0 for all nine explicit reads. These included
empty and binary data, a non-UTF-8 name, a 9,999-byte file and depth 16.

Direct tests covered every byte inside a name, the 4,095-byte maximum
path and 12 invalid paths. The host rejected 21 unsupported paths,
endpoints or sources plus missing and corrupt blobs. Git read the
executable fixture, which this tree profile excludes. The
[upstream t7007 suite](upstream.log) passed all 18 tests on Git itself.
[Watch the 24-second recap](demo.mp4).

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
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread trees commits treelink commitlink showfile |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/showfile/check.sh negative
docker exec "$box" bash /rt/rattle/showfile/check.sh
grep -E '^[0-9a-f]{64}  (blob|frames|unframe|loosepath|looseread|trees|commits|treelink|commitlink|showfile)/' evidence/showfile/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Run `GIT_TEST_DEFAULT_HASH=sha1 sh t7007-show.sh` in the compiled Git
test directory. For manual use reproduce the layout of
[check.sh](../../showfile/check.sh) with all four tested candidates.
From their common parent run
`python3 showfile/show.py OBJECT_DIRECTORY COMMIT_ID PATH`.
Success emits the exact bytes with exit 0. Lookup failures return 2
with empty stdout.
