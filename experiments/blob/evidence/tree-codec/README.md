# Milestone 6 · decoding Git tree bodies

[Video](demo.mp4) · [Interactive replay](demo.html) · [Timed transcript](demo.json) · [Full build](full1.log) ·
[Checked binaries and Git comparisons](checked.log) · [Development failures](attempts/README.md)

The [reader](../../trees/read.rs) consumes an uncompressed Git tree body.
There is no object header, length table or entry count. It returns records
that the [writer](../../trees/main.rs) can consume. Each record contains
a directory flag (0 or 1), a one-byte name length, the name and 20 raw ID
bytes. The reader exits 2 with no stdout on rejection. Empty input succeeds
and produces no bytes.

## What Rattle proves

[Implementation and contracts](../../trees/src/lib.rt) · [Model](../../trees/specs/Lib.antt) ·
[Proofs](../../trees/proofs/Lib.antt) · [Termination and loop invariants](../../trees/proofs/Invariants.antt)

The body contains a sequence of `100644 ` or `40000 `, a 1–255 byte name
without NUL or slash, NUL and exactly 20 ID bytes. The limit is 9,999
bytes. Every earlier entry must sort strictly before every later entry
using unsigned byte keys ending in virtual NUL for files or slash for
directories. Raw names must differ across every pair, regardless of mode.
The [nonadjacent collision](../ordering/witness.log) still fails.

1. **Serialization followed by decoding.** For any ordered list in the
   profile with a body within the cap, `round_trip` calls the exact-size
   encoder and then the decoder. It guarantees success, the original
   count and the original entries in order, including modes and all ID
   bytes. The destination needs at least one slot per entry and scratch
   needs at least the body length. Extra capacity is allowed.
   `wire_round_trip` also calls the original `serialize` on wire bytes.
   Its first flag reports serializer success. On success the decoder
   succeeds and the recovered prefix reconstructs those wire bytes.
2. **Decoding followed by serialization.** On success `decode` guarantees
   the profile, order and cap. Both the model output of the recovered
   prefix and the actual bytes written by `encode` into the scratch prefix
   equal the entire input. Only the returned count of slots is meaningful.
3. **Injectivity.** For two profiled lists with equal serialized bodies,
   `unique` applies recovery with a common slot bound, the sum of the two
   counts. The counts need not agree in advance. `injective` concludes
   equality of the entries and of their wire encodings. The serializer's
   wire reconstruction postcondition carries this to successful inputs.
   No object ID comparison enters the proof.

### Why success is required

The bounded parser `project` tentatively chooses mode width from the first
byte, scans at most 256 bytes for NUL and takes up to 20 ID bytes. It may
produce a guess for a malformed input. The decoder checks the fields, size
and ordering, encodes the proposal, and compares every byte. Even an input
that differs only in the spelling of its mode has to pass that final check.

The reverse direction has an independent proof. `name_width` inducts over
a clean name up to its delimiter. `read_fields` proves that the following
20 bytes are the exact ID and the rest is the original suffix. `recover`
inducts over entries, considering both mode prefixes. It needs only the
field profile and enough slots. It does not assume that parsing succeeds.
The executable validators also prove the reverse implications on valid
input. Together these facts discharge the decoder's acceptance condition
for every supported serialization.

The [always-fail mutation](negative.log) forces the final result to false.
Even the empty body would fail. Rattle rejects the acceptance obligation
at the return in `decode`. The [ordering mutation](order-control.log) only
compares raw names for equal modes. Rattle rejects that change too.
[Restoration](restored.log) produced the original theorem and binary hashes.

## Differential checks and trust

The [harness](../../trees/codec.py) creates a temporary SHA-1 repository.
It asks compiled Git 2.98.0 at `dec13ab65fd1479d0d70a320aeac692fd289dcf2`
to build trees with `mktree --missing -z`, reads their bytes with
`cat-file tree` and checks the records against `ls-tree -z`. Python checks
the sort order, body and framed digest independently. The tested reader
receives Git's bytes directly. Its output must equal the expected wire
bytes and pass through the tested writer back to Git's exact body.

- 55 Git round trips cover empty, binary, prefix-sensitive, dense and
  seeded trees. One tree has 353 directories, including every allowed
  one-byte name. Each mode reaches the exact 9,999 byte boundary.
- 90 expected rejections cover truncations, malformed and noncanonical
  modes, extra bytes, forbidden names, order, duplicates, oversized bodies
  and unsupported modes. Truncating exactly between complete entries
  leaves a valid shorter tree, checked separately.
- Git accepted executable, symlink and gitlink entries in this run.
  Their rejection is a profile restriction. The other rejection assertions
  describe this decoder's policy and make no claim about Git's diagnostics.

The independent [byte substitution check](../../trees/substitutions.py)
changes each position of a minimal file and directory record to every
other byte. These 14,535 inputs test the reader directly. The expected
result depends on the position alone except for the name, which excludes
NUL and slash. Every ID substitution must preserve the exact changed ID.
[Both sweeps passed](substitutions.log). The reader accepted 5,353
changes per mode and rejected 1,787 directory and 2,042 file changes.
The sweep covers two minimal fixtures.

The [build targets](../../trees/BUILD.bazel) use O3 with fallback disabled.
The first full build checked both executable verdicts. Subsequent builds
reuse local Bazel actions. The [recorded replay](checked.log) compares
both isolated test copies byte for byte with the verdict outputs and
records the eight tree input digests. The [Git oracle comparison](../ordering/oracle.log)
documents the pinned binary. The recording condenses real terminal output
to 26 seconds with selected lines and abbreviated hashes. The failure and
success screens, seeking and replay were checked in isolation. The
36-second silent MP4 shows the same events with longer reading times.
It was captured from the player in an isolated browser profile and
reviewed after encoding.

The [regression manifest](inputs.log) identifies the four original suites.
Each ran in its own temporary directory. All four test copies matched
their executable verdicts, and the harness digests matched the local
sources. The tree suite uses the rebuilt writer from the codec run.
The [four-suite regression](regression.log) exited successfully. It covered
1,901 writer invocations, 81 blob round trips and 405 malformed frames,
27 commit bodies and nine rejections, plus Git's rejection of a NUL
message. All 10,120 blob comparisons and 120 CLI checks reproduced the
[original output](../comparison.log) byte for byte.

The trust boundary includes the model, Rattle and its dependencies,
compiler and build environment, runtime and available resources. The
reader allocates 357 slots because a valid entry needs at least 28 bytes.
The adapters' stdin, allocation, wire printing and process behavior are
tested outside the inverse laws. The all-pairs checks are quadratic.
The independent Git comparisons are finite. Neither the proofs nor these
tests establish hash security, general Git equivalence, object existence,
safe paths, fsck, persistence or graph semantics.

## Reproduce

From `experiments/blob` use a fresh Linux amd64 Docker environment and a
disposable checkout. Run `bash setup.sh` then `bash reference.sh` for the
pinned inputs and Git build. With an equivalent prepared container set
`BOX` instead of the default `vgblob`. Run sequentially because the
controls temporarily edit and restore container sources.

```sh
bash trees/replay.sh codec-negative
bash trees/replay.sh codec
bash trees/replay.sh substitutions
bash trees/replay.sh negative
bash trees/replay.sh all
```

For a new capture, `python3 trees/record.py codec` repeats the first two
commands and replaces the corresponding logs and timed transcript here.
Then run `python3 trees/play.py codec` to rebuild the self-contained HTML.
The logged output omits trailing whitespace.
