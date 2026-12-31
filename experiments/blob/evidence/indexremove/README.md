# Remove one staged path

Filter the ordered stage-zero snapshot by exact raw path. Keep the original
ID, name and order of every other entry. An absent path leaves the snapshot
unchanged. Do not open or remove any worktree file.

Compare with Git update-index --force-remove using separate indexes in
private repositories. Challenge prefix siblings, nested raw names, staged
changes, absent targets, the last entry, stale data and lock contention.

## Evidence and limits

Rattle proves acceptance exactly for M32 snapshots and M29 path syntax
with fixed scratch space. The output equals the ordered filter on typed
pairs. Its length stays equal exactly when the path is absent, in which
case the entire list stays equal. The [initial syntax failure](syntax.log)
led to naming the dummy ID predicate in the spec. The [build](build.log)
passed and the [negative control](negative.log) caught replacing equality
with less-than.

The [checked run](checked.log) matches four executable copies to verdicts
and records 72 source inputs. The [test](../../indexremove/test.py) compared
seven staged listings and tree IDs with Git dec13ab65fd1479d0d70a320aeac692fd289dcf2,
through 128 entries. Stale snapshots, foreign locks, six invalid paths and
a bad checksum failed closed. All 15 [upstream tests](upstream.log) passed
on Git. The [24-second demo](demo.mp4) shows the proof control and results.

The Rust packet adapter, Python orchestration, SHA-1 library, filesystem,
locking, compiler and verifier remain trusted. Use a private standalone
SHA-1 repository with cooperative writers, regular stage-zero 100644 files
and a v2 index with at most a TREE extension. A changed snapshot regenerates
stat fields and drops that cache. An absent target preserves the original
index bytes after checking under lock. The driver never deletes a worktree
file. No recursive pathspec handling or conflict stages are supported.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexremove indexupdate |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/indexremove/check.sh negative
docker exec "$box" bash /rt/rattle/indexremove/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexremove|indexupdate)/' evidence/indexremove/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t2103-update-index-ignore-missing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2107-update-index-basic.sh` in the test directory.
The [check script](../../indexremove/check.sh) assembles sibling
packages, copies the tested binaries and runs the temporary repository test.
Use only disposable repositories. This writes objects and stages files.
