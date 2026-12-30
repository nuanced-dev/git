# Git tree ordering and uniqueness

[Play the recorded run offline](demo.html) · [Timed transcript](demo.json) ·
[Mutation](negative.log) · [Restored build and tests](checked.log) ·
[Minimal example](witness.log) · [Development diagnostics](attempts/README.md)

## Evidence

The [earlier replay](baseline.log) covers the four original milestones.
The [new run](checked.log) checks the full tree package against the
standard library. Its theorem SHA-256 is
`f27f16cad7c3b6470a9cf5fe2d3f2eb0707315a3c71f380b451e5547e4283fb2`.
The optimized candidate, executable verdict and isolated test copy matched
byte for byte with SHA-256
`0400e856296b7f9f57f7a47d7a7e0f1d833c835562e761ed5c0c2fed858954ed`.

All seven tree inputs matched the logged digests. All 1,901 invocations
gave the expected status and bytes. The suite covered 132 ordered pairs
and all 1,728 triples over six names in two modes. Exactly 160 triples
passed. Other cases included the 9,999 and 10,000 byte boundaries in both
modes, a duplicate separated by 300 entries, a late inversion and 24
malformed inputs. Every accepted body also passed the Git ID comparison.

The 33-second offline replay condenses 159 seconds of terminal output.
The proof failure and final results were visually reviewed against the logs.

The Git oracle is the original Git 2.98.0 binary from the
[manifest](../manifest.log). The replay compares tree.c to Git commit
`dec13ab65fd1479d0d70a320aeac692fd289dcf2`. A second build under
`/oracle` had a different file digest. [Temporary copies](oracle.log)
matched after `objcopy --strip-debug --remove-section=.note.gnu.build-id`.
The tests used the original unstripped binary.

## What success means

The example has file `a`, file `a.c`, then directory `a`. The keys are
strictly increasing because NUL sorts before dot and dot before slash.
Adjacent names differ. The first and third names still collide. Removing
the raw-name comparison leaves the key test intact and reopens the proof
of `before`.

The [total serialize function](../../trees/src/lib.rt) takes the complete
wire input, entry slots and output space. On a true return, its five
postconditions refer to the **same** final list of entries.

1. Reconstructing the wire bytes yields exactly the input, including every
   flag, width and ID. The empty suffix requires empty input.
2. Each entry has a name of 1–255 bytes without NUL or slash and a 20-byte ID.
   Flags 0 and 1 select modes 100644 and 40000.
3. For every i < j the unsigned byte key at i is strictly less than the
   key at j and their raw names differ. Keys append NUL for files and
   slash for directories. The [model](../../trees/specs/Lib.antt) tests
   each head against its entire suffix, then recurs on the suffix.
4. The output is at most 9999 bytes.
5. It is exactly the concatenation in input order of mode, space, name,
   NUL and raw ID for each entry.

[Termination measures](../../trees/proofs/Invariants.antt) decrease with
the remaining slots, entries or bytes. [Proofs](../../trees/proofs/Lib.antt)
use slice equality for names, take/drop reconstruction for parsing and a
write-back invariant for the encoder. The all-pairs cost is quadratic in
entry count. The cap allows at most 357 entries of minimum size 28.

## Trust and coverage

The Rust [adapter](../../trees/main.rs) predicts buffer sizes and handles
I/O, allocation, exit status and the call to serialize. Its early exits
can reject malformed or oversized input before the verified code runs.
The implication proves no completeness claim or behavior on false.
The older lower-level encode and checked entry points alone confer no
ordering guarantee. The experiment trusts the specification, Rattle and
its dependencies, compiler, build environment, runtime, resources and I/O.
The binary comparison binds the tests to the verdict output. It does
not independently certify machine code or the compiler supply chain.

The [harness](../../trees/test.py) compiles Git's base_name_compare
directly from the pinned tree.c. Raw-name uniqueness is a separate profile
rule. Python constructs expected bytes and hashes the independently framed
body. Compiled Git hashes the accepted candidate body with hash-object.
These are finite differential checks. The proof contains no claim of C
equivalence, hash security, fsck acceptance, safe checkout, object existence,
storage or graph validity. No production Git code changes.

## Reproduce

From experiments/blob in a fresh disposable checkout, run `bash setup.sh`
then `bash reference.sh` with Docker supporting Linux amd64. Both fetch or
build pinned inputs. Use a dedicated container, default vgblob, or set BOX
for an equivalent prepared container. Run these sequentially.

- `bash trees/replay.sh negative` removes the name guard inside the container,
  checks the diagnostic and restores the source on exit.
- `bash trees/replay.sh` builds, compares the verdict and runs the tree tests.
- `bash trees/replay.sh all` also exercises blob, decode and commit packages.
- `python3 trees/record.py && python3 trees/play.py` replaces the recording
  and logs here with a new negative and restored run. The browser player
  displays selected lines with recorded elapsed times and compresses long
  waits. Logs omit trailing whitespace. The replay script pins the compiler
  digest and the checked log records input, theorem and executable digests.
