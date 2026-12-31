# Unstaged changes for one tracked regular file

Compare the bytes of a staged blob with an optional worktree file. Each side
is bounded to 9,999 bytes. Reject a missing-file tag carrying bytes. A missing
worktree file means deleted even when the index holds an empty blob. A present
file is modified exactly when its bytes differ from the staged version.

Check Git output bytes and exit status with literal paths. Challenge the empty
and missing cases, staged edits, raw names, both size boundaries, symlinks
and a missing staged object. Errors opening index or object data must never
produce a deletion.

## Scope and trust

Use `python3 /path/to/workdiff/diff.py --literal-pathspecs diff --no-renames --name-status -z -- PATH`
from the root of a stable private repository with the sibling layout below.
This is a single tracked literal path in the [M47 index profile](../indexlookup/README.md)
with a readable loose blob. A change emits M or D, NUL, the original path
and NUL. Equality emits nothing. Unsupported reads exit 2.

Use a case-sensitive POSIX filesystem, raw bytes without attributes, filters
or line-ending conversion, no submodules and non-executable regular files.
The reader checks descriptors relative to each directory without following
symlinks. It distinguishes a missing worktree component from failure to
read the index or a staged blob. It assumes no concurrent modifications.
It compares bytes directly and does not implement Git's stat cache,
mode changes, directories, symlinks, untracked files or pathspec expansion.

The [Rattle classifier](../../workdiff/src/lib.rt) proves acceptance, rejection
and status for supplied bytes and a presence bit. Trust the specification,
Rattle toolchain, argument and packet handling, Python filesystem and output
code, zlib and hashlib. The driver composes the checked pieces under test.
The [build](build.log) used O3 with fallback disabled. The [negative control](negative.log)
changed deletion to equality and failed the status obligation.

## Results

The [first comparison](refresh.log) caught a change to the shared index
after an empty file was restored. The [revised test](../../workdiff/test.py)
gives Git a private byte-identical index for each query. Git refreshed its
copy twice. The candidate always preserved the original bytes.

The [checked run](checked.log) matched four tested executables to their
verdicts. All 91 package input hashes matched the checkout and all 82
dependency inputs matched the public parent. Git at
`dec13ab65fd1479d0d70a320aeac692fd289dcf2` and the candidate matched in
14 comparisons including a last-byte change at 9,999 bytes, a raw nested
name and restoring HEAD bytes over a different staged version. Nine path
and mode cases, two broken staged objects and four malformed packets were
refused. Git passed [104 upstream tests](upstream.log).
The [24-second demo](demo.mp4) summarizes the new checks.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexfile indexsnapshot frames unframe loosepath looseread indexencode indexsequence indexpaths oidcodec indexlookup workdiff |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/workdiff/check.sh negative
docker exec "$box" bash /rt/rattle/workdiff/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexfile|indexsnapshot|frames|unframe|loosepath|looseread|indexencode|indexsequence|indexpaths|oidcodec|indexlookup|workdiff)/' evidence/workdiff/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh` in the test directory. Repeat with t4002-diff-basic.sh.
The [check script](../../workdiff/check.sh) assembles sibling
packages, copies the tested binaries and runs the temporary repository test.
Use only disposable repositories. This writes objects and stages files.
