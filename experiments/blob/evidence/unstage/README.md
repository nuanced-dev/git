# Restore one staged path from HEAD

For one literal path and a supplied HEAD blob ID, require the proposed
stage-zero snapshot to contain that exact ID. An empty ID denotes absence
from HEAD and requires an existing index entry to disappear. Reject a path
missing from both snapshots. Preserve every unrelated ID and path, reject
extra changes and never modify the worktree.

Compare staged additions, edits, deletions and unchanged entries with
Git restore --staged. Test stale snapshots, held locks and broken HEAD
objects. Assume a stable committed HEAD in a private SHA-1 repository.

## Results and limits

The [kernel](../../unstage/src/lib.rt) specializes M58 to a single path.
The [specification](../../unstage/specs/Lib.antt) spells out exact
replacement or removal and preservation in both directions. After a
[missing list import](syntax.log), the [proof](build.log) passed.
The [negative control](negative.log) caught swapping the ID and path.

The [receipt](checked.log) records 178 inputs and 12 executable copies
identical to their verdicts. The [test](../../unstage/test.py) matched
six staged listings and tree IDs with Git
dec13ab65fd1479d0d70a320aeac692fd289dcf2. A path absent from both
returned exit 1 and empty stdout on both sides. Later worktree edits
and an unrelated staged edit survived. A competing Git update won.
Foreign locks and missing or corrupt HEAD blobs caused refusal.
All 27 [upstream tests](upstream.log) passed on Git.
See the [24-second demo](demo.mp4).

The [driver](../../unstage/restore.py) resolves HEAD through M48,
reads any referenced blob, prepares an M36 update or M56 deletion,
and checks the result before M34 installation. The proof starts at
the supplied HEAD ID or confirmed absence. Trust includes that lookup,
the packet adapters, Python, filesystem, hashing, zlib, locking, rename
and verification tools. Use a stable committed HEAD, supported loose
objects and a private standalone SHA-1 repository under M55 limits.
Only one literal regular-file path is supported. Directory pathspecs,
conflict stages, file-directory replacements and diagnostic text are
outside scope. Index stat fields and TREE cache may be regenerated.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexfile indexsnapshot frames unframe loosepath looseread indexencode indexsequence indexpaths oidcodec indexlookup trees commits commitlink listtree directref headref indexupdate indexremove stagepath addfile stagebatch batchcheck indexinstall indexwrite unstage stagediff checkedbatch loosewrite |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/unstage/check.sh negative
docker exec "$box" bash /rt/rattle/unstage/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexfile|indexsnapshot|frames|unframe|loosepath|looseread|indexencode|indexsequence|indexpaths|oidcodec|indexlookup|trees|commits|commitlink|listtree|directref|headref|indexupdate|indexremove|stagepath|addfile|stagebatch|batchcheck|indexinstall|indexwrite|unstage|stagediff|checkedbatch|loosewrite)/' evidence/unstage/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t2070-restore.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2072-restore-pathspec-file.sh` in the test directory.
The [check script](../../unstage/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This writes objects and stages files.
