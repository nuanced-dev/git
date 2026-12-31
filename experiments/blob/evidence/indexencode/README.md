# Milestone 29 · encode one synthetic index entry

Write one SHA-1 version 2 stage-zero entry as created by Git's
`update-index --index-info`. The [specification](../../indexencode/specs/Lib.antt)
requires a 20-byte ID and a [supported path](../indexentry/README.md).
Stat fields are zero except for mode 100644. Store the path length as two
big-endian bytes, preserve the raw path and append one to eight zeros to
reach the next eight-byte boundary.

Prove exact acceptance, output and length with adequate space. Compare
with Git across all alignments and both path length bytes. Check recovery
through the milestone 24 reader. No index file replacement or object lookup.

## Proof and trust boundary

The [total writer](../../indexencode/src/lib.rt) takes a buffer of at
least 4,160 bytes. It accepts exactly the specified ID widths and paths.
The returned length and every byte of the used prefix agree with the
specification. The limit is 16 components of at most 255 bytes each,
4,094 bytes total, with no empty, dot, dot-dot or literal `.git`
component and no NUL. The ID is opaque, including all-zero values.
This is a binary format contract. Git may reject particular IDs or names
under repository or platform policy.

The [optimized build](build.log) passed after fixing a [reserved name](syntax.log),
a [missing list import](imports.log) and a [byte equality proof](equality.log).
The checker, compiler, model and Rust I/O are trusted. This step tests
reader recovery separately. A universal theorem composing the two
directions remains work for the next step.

## Results

The [negative control](negative.log) changed the mode from 100644 to
100645 and failed the output proof. After restoration the two tested
binaries matched their verdicts. All 23 package inputs matched the
[receipt](checked.log).

The [differential test](../../indexencode/test.py) matched all 13 entries
from Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 in a temporary
repository. Cases include every padding length, non-UTF-8 names and
255, 256 and 4,094 path bytes. The reader recovered each ID and name
and left the next 256 bytes intact. The writer rejected five wrong ID
widths and twelve invalid or unsupported paths. Git uses a length
sentinel for 4,095 bytes, outside this profile.

All ten [upstream t2107 tests](upstream.log) passed on Git itself.
The [24-second demo](demo.mp4) shows the measurements and proof control.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexencode |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/indexencode/check.sh negative
docker exec "$box" bash /rt/rattle/indexencode/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexencode)/' evidence/indexencode/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t2107-update-index-basic.sh` in the test
directory. The writer reads one byte giving the ID width, that many
ID bytes and the remaining path bytes on stdin. Success returns the
binary entry. Rejection exits 2 with no output.
