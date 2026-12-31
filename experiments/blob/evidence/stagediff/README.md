# One staged change against HEAD

Given optional full IDs in HEAD and the index, require an empty slot for
absence or 40 bytes for presence. Reject other widths. Equal slots emit
nothing. Otherwise an empty old slot means added, an empty new slot means
deleted and two different present slots mean modified. Compare exact bytes.
The caller supplies canonical IDs and checks object types and existence.

Compare single literal regular paths against Git with rename detection
disabled. Exercise raw names, nested paths, edits after staging, deletion,
unchanged and missing paths. Fail closed on invalid snapshots, bad objects
and directory queries. Preserve index bytes.

## Boundaries

Run the [driver](../../stagediff/diff.py) from the repository root using
`python3 /path/to/stagediff/diff.py --literal-pathspecs diff --cached --no-renames --name-status -z -- PATH`
in the sibling layout below. One change emits its letter, NUL, the exact
path bytes and NUL. An unchanged path emits nothing. Failure exits 2.

Use a stable private SHA-1 files repository with an existing supported HEAD
commit, M22 trees and an M26 index. A query names a regular 100644 file
on either side or neither. Exclude directory pathspecs, renames, mode changes,
unmerged entries, packed storage, missing indexes and unborn branches.
A directory on either side is rejected even if Git would expand it. Git may
report a status using IDs alone. Here each selected blob must be readable
and at most 9,999 bytes. Only selected paths and traversed trees are checked.

The [total classifier](../../stagediff/src/lib.rt) proves the four cases
and width checks. Canonical spelling comes from the earlier checked ID
producers. The proof assumes the specifications and Rattle toolchain.
Trust Python for orchestration, tree row splitting, directory detection,
filesystem access, hashlib and zlib, and the CLI for framing. Tests exercise
these connections and the final NUL-delimited output.

## Results

- [Rattle build](build.log) and [negative control](negative.log). Returning D
  for an addition failed the status proof. The restored [checked run](checked.log)
  matched eight tested executables to their verdicts and 127 inputs to the
  checkout. All 118 dependency inputs also matched the published parent.
- The [differential test](../../stagediff/test.py) matched Git
  `dec13ab65fd1479d0d70a320aeac692fd289dcf2` in 11 comparisons of bytes
  and exit status. Restoring a file's original bytes in the worktree left
  its staged change visible. Deleting an unchanged file from disk produced
  no staged change. All reads preserved the index.
- Six malformed ID widths, six missing or corrupt objects, two invalid
  paths, one directory and a checksum failure were refused.
- [Upstream tests](upstream.log) passed 41 format and 63 basic diff cases
  on Git. The [24-second demo](demo.mp4) summarizes this increment.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexfile indexsnapshot frames unframe loosepath looseread indexencode indexsequence indexpaths oidcodec indexlookup trees commits commitlink listtree directref headref stagediff |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/stagediff/check.sh negative
docker exec "$box" bash /rt/rattle/stagediff/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexfile|indexsnapshot|frames|unframe|loosepath|looseread|indexencode|indexsequence|indexpaths|oidcodec|indexlookup|trees|commits|commitlink|listtree|directref|headref|stagediff)/' evidence/stagediff/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh` in the test directory. Repeat with t4002-diff-basic.sh.
The [check script](../../stagediff/check.sh) assembles sibling
packages, copies the tested binaries and runs the temporary repository test.
Use only disposable repositories. This writes objects and stages files.
