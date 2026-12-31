# Reading bounded Git commit bodies

The [language](../../commits/specs/Lib.antt) is the image of the existing
serializer on its CLI profile. Input starts at the first byte of the body.
A tree line, zero to two parent lines in order, author and committer
lines, one blank line and the remaining message are required in that order.
Each header has one literal space after the lowercase keyword and ends in LF.
IDs are exactly 40 lowercase hexadecimal bytes. Identity payloads have
1–255 bytes excluding LF and NUL. The message can be empty and can contain
any bytes except NUL. The whole body fits in 9,999 bytes.

Reject outside this language with status 2 and empty stdout. On success
emit the existing length-prefixed writer input, preserving every payload byte.
A third parent, signatures, encoding headers and SHA-256 IDs are outside
this profile. No date, email, ancestry or object existence check is implied.
Repeated parents are retained. Text that resembles headers after the blank
line is message data.

The unrestricted writer alone cannot be injective. A missing first parent
followed by a present second parent aliases a single first parent. The CLI
uses a count and never produces that hole. The formal domain excludes it
and excludes LF injection in identity lines independently of the reader.

## Milestone 7 evidence

[Watch the 24-second recap](demo.mp4) of recorded proof and test output.
The four scenes excerpt the logs below, with timing edited for reading.

- The [Rattle kernel](../../commits/src/lib.rt) projects possible fields,
  validates their profile, writes them through the original encoder and
  compares every byte. On success the scratch output equals the input.
  Ignore returned fields on failure. Supply scratch of exactly the body
  length. The [CLI](../../commits/read.rs) allocates that amount.
- The [recovery proof](../../commits/proofs/Lib.antt) establishes field
  recovery on the model output without a decoder success hypothesis.
  It uses fixed widths for IDs and proves the first LF ends each identity.
  The executable `round_trip` calls the writer and reader and requires
  success and equality to the original six fields. Applying recovery
  twice proves `unique` and hence serialization injectivity before hashing.
  An [earlier combined proof](attempt.log) hit the case split limit.
  Explicit steps now compose the field lemmas. The model groups the
  same concatenations to the right.
- The [full build](build.log) checked both optimized targets with
  [fallback disabled](../../commits/BUILD.bazel). Forcing rejection of
  every body [failed the acceptance obligation](negative.log). After
  restoration, [the checked run](checked.log) matched ten source hashes
  and both executable copies to their verdict files. Cached actions
  were reused. The original 27 writer cases and nine rejections passed.
- [Differential tests](../../commits/codec.py) compared 26 real Git
  bodies and IDs, including roots, both merge orders and 9,998/9,999
  bytes. Four 10,000-byte bodies, 158 header prefixes and 19 other
  malformed or excluded bodies were rejected. A message prefix after
  the blank line can itself be a valid message. Git rejected NUL but
  accepted extra headers and a three-parent commit outside this profile.
  Accepting a signature header here says nothing about signature validity.
- [A separate shell check](../../commits/merge.sh) compared both parent
  slots against Git's %P output, reversed the parents, and preserved an
  unterminated message with a header-like line [in both cases](merge.log).
  All five [upstream t1100 checks](upstream.log) passed on compiled Git.
  They exercise the oracle. The differential test uses the same root
  fixture with the replacement reader and writer.

Trust the specification, Rattle checker, compiler, standard library
contracts, runtime and adequate memory and stack. The byte protocol
adapters, process I/O, allocations, Git itself and hash library remain
outside the proof. Neither hash injectivity nor repository validity is
claimed. This work covers uncompressed bodies only.

## Replay

From `experiments/blob`, use an isolated container prepared by
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
Use a disposable workspace for the mutation. The checker restores the
source before the positive build. On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - commits | docker exec -i -w /rt/rattle "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
docker exec -w /rt/rattle "$box" bash commits/check.sh negative
docker exec -w /rt/rattle "$box" bash commits/check.sh
docker exec -w /rt/rattle "$box" bash -ec '
  cd bazel-bin/commits
  cmp reader reader.verdict
  cmp candidate candidate.verdict
  bash /rt/rattle/commits/merge.sh'
grep -E '^[0-9a-f]{64}  commits/' evidence/commit-codec/checked.log | shasum -a256 -c -
```

For an independent upstream run, build the same Git revision in fresh
storage with the test helper and wrapper targets.

```bash
work=$(docker exec "$box" mktemp -d)
git -C ../.. archive dec13ab65fd1479d0d70a320aeac692fd289dcf2 |
  docker exec -i -w "$work" "$box" tar xf -
docker exec -w "$work" "$box" bash -ec '
  make -s -j2 NO_TCLTK=YesPlease NO_GETTEXT=YesPlease NO_CURL=YesPlease NO_EXPAT=YesPlease all t/helper/test-tool bin-wrappers/git
  cd t
  GIT_TEST_DEFAULT_HASH=sha1 sh t1100-commit-tree-options.sh'
```
