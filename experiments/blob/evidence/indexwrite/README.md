# Milestone 33 · serialize a complete index

Given a [compatible stage-zero snapshot](../indexpaths/README.md)
and a supplied 20-byte digest, emit the exact version 2 DIRC header
with the entry count, the ordered synthetic records and that digest.
No extensions. Prove both directions of acceptance, byte identity
and length against the [specification](../../indexwrite/specs/Lib.antt)
with sufficient space.

Use a trusted host to compute SHA-1 over precisely the bytes preceding
the trailer. Compare complete files against Git, then ask Git to list
and write trees using the emitted indexes in isolation. The command
outputs bytes on stdout and never installs an index.

## Proof and trust

The [total encoder](../../indexwrite/src/lib.rt) uses milestone 23
for the header and milestone 32 for the conflict-free records. It
requires 4,160 scratch bytes, a 532,480-byte record buffer and at least
532,512 output bytes. The [optimized build](build.log) proves exact
acceptance, returned length and bytes for the used prefix. Lowering
the entry limit to 127 [failed the acceptance proof](negative.log).

The [host](../../indexwrite/emit.py) first supplies a zero trailer,
hashes the returned prefix with hashlib and requests the same encoding
with that digest. It checks the entire second result against the first
prefix and computed digest before printing. Trust includes this logic,
hashlib, Rust packet decoding and I/O, the formal model, checker and
compiler. The proof treats the supplied digest as opaque. Object
existence, on-disk installation, optional extensions, nonzero cached
stat fields and preservation of an existing index are outside scope.

## Results

The [receipt](checked.log) records the verdict-matched executable
and 46 locally rechecked package files. The [test](../../indexwrite/test.py)
compared five complete indexes with Git dec13ab65fd1479d0d70a320aeac692fd289dcf2.
It used separate temporary index paths, adding and removing one seed
entry for the empty case because an empty update can leave no file.
Each nonempty reference started from an absent index. All bytes matched,
from the 32-byte empty file through 532,512 bytes at capacity.

Git produced identical stage listings and tree IDs for each pair.
Five marker trailers changed only the final 20 bytes. Seven rejected
requests emitted nothing. The default index remained absent.
The [upstream baseline](upstream.log) covers t1600, t2107 and t0090
on Git itself with 46 passes and six expensive tests skipped.
The [24-second demo](demo.mp4) shows the comparisons and proof control.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/indexwrite/check.sh negative
docker exec "$box" bash /rt/rattle/indexwrite/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite)/' evidence/indexwrite/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t2107-update-index-basic.sh` in the test
directory. Repeat with t1600-index.sh and t0090-cache-tree.sh.
With the candidate beside emit.py, feed `python3 emit.py` zero or more
packets consisting of a raw 20-byte ID, two-byte big-endian path length
and that many path bytes. Success prints the whole binary index.
Rejection exits 2 with empty stdout. For direct candidate calls prepend
the supplied 20-byte trailer to the packet stream.
