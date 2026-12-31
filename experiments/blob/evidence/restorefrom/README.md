# M66 · Restore one staged file from an ancestor

For `--literal-pathspecs restore --source=HEAD~N --staged -- path`, bind M65’s parsed distance and literal path to the lookup and M62’s staged transition. Require exact agreement with the supplied distance and path. Restore the supplied source blob ID or delete the existing index entry if absent at source. Reject absence on both sides. Preserve every unrelated staged pair.

Compare Git stage listings, tree IDs, exit status and worktree bytes for edits, deletions, additions and reversed merge parents. Challenge mismatched distances, path substitution, stale snapshots, locks and damaged blobs. Only run in disposable repositories.

## Scope and trust

The [specification](../../restorefrom/specs/Lib.antt) requires a valid selector, equal numeric distance, byte-identical path and the [M62](../unstage/README.md) transition. The [total checker](../../restorefrom/src/lib.rt) proves both directions for typed snapshots with 4,160 and 532,480 bytes of scratch space. A supplied empty ID represents absence. The checker cannot establish which object actually occupies a repository path.

The [driver](../../restorefrom/restore.py) resolves the source with M64 and walks M22 listings before checking the loose blob and proposing an index change. The host remains responsible for source lookup, packet transport and composition, hashing, decompression and filesystem operations including M34 locking. Trust also includes Rattle’s rules and toolchain. Assume stable private standalone loose SHA-1 history, the M7 commit profile and supported 100644 files. Use a version 2 stage-zero index of at most 128 entries with no extensions except optional TREE. Rewriting may discard cached stat and tree metadata. No directory pathspecs, packed objects, sparse indexes or file/directory replacements.

An [incomplete draft](draft.log) failed compilation before the [optimized build](build.log) succeeded with fallback disabled. Removing the distance comparison [failed the theorem](negative.log). The check restores the original source. Pinned Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` independently passed [65 upstream tests](upstream.log) from t2070, t2072 and t6101.

## Results

The [isolated test](../../restorefrom/test.py) matched Git on seven successful stage listings and tree IDs, including a reversed merge, a raw colon name and literal brackets. Both returned 1 for a path missing from source and index. Worktree contents and the unrelated staged edit survived. Contention preserved a foreign lock and a competing index update. Missing or corrupt ancestor blobs failed without staging deletions. Five invalid or excluded sources and separate distance and path substitutions were rejected.

The [checked run](checked.log) compared 14 executable copies to their full verdicts. All 200 package input hashes matched, including 191 files from the public parent. The [reviewed 24-second demo](demo.mp4) shows the merge choice, index comparison and failure checks.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexfile indexsnapshot frames unframe loosepath looseread indexencode indexsequence indexpaths oidcodec indexlookup trees commits commitlink listtree directref headref indexupdate indexremove stagepath addfile stagebatch batchcheck indexinstall indexwrite unstage ancestor ancestorfile rebuild restorefrom stagediff checkedbatch loosewrite |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/restorefrom/check.sh negative
docker exec "$box" bash /rt/rattle/restorefrom/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexfile|indexsnapshot|frames|unframe|loosepath|looseread|indexencode|indexsequence|indexpaths|oidcodec|indexlookup|trees|commits|commitlink|listtree|directref|headref|indexupdate|indexremove|stagepath|addfile|stagebatch|batchcheck|indexinstall|indexwrite|unstage|ancestor|ancestorfile|rebuild|restorefrom|stagediff|checkedbatch|loosewrite)/' evidence/restorefrom/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t2070-restore.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2072-restore-pathspec-file.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh` in the test directory.
The [check script](../../restorefrom/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This writes objects and stages files.
