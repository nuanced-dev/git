# Independently check a staged batch

Given an old snapshot, a literal batch and a proposed snapshot, validate
both M32 snapshots and the M57 request. An empty edit ID requires a path
present before and absent afterwards. Every other edit must match the
new path and raw ID exactly. Every unrelated old pair must remain and
every unrelated new pair must have existed. Require both directions.

Compare with Git staging in private repositories. Challenge proposals
with missing or injected siblings, swapped IDs, ineffective deletions,
impossible requests and invalid order. This milestone checks transitions
without changing any index.

## Results and limits

The [Rattle kernel](../../batchcheck/src/lib.rt) terminates and accepts
exactly the [specified transitions](../../batchcheck/specs/Lib.antt)
with fixed scratch space. It reuses the M32 and M57 validators and M47
lookup. The [build](build.log) passed. The [negative control](negative.log)
removed the reverse scan, which would have allowed an extra unrelated
entry. The proof rejected this change.

The [checked executable](checked.log) matched its full verdict byte for
byte. The receipt lists 70 source inputs. The [test](../../batchcheck/test.py)
accepted four real transitions from Git dec13ab65fd1479d0d70a320aeac692fd289dcf2
and rejected 15 invalid cases. In a three-path example with two possible
IDs or absence per path, exactly one of 27 proposals passed. At 128 entries
and 16 edits the checker caught losing the last sibling. Git passed 58
[upstream tests](upstream.log) with six prerequisite skips.
See the [24-second demo](demo.mp4).

This is a read-only checker over typed path and ID pairs. It checks the
final state independently of the edit algorithm. It does not establish
object existence, worktree observations, intermediate size bounds or
atomic publication. The Rust packet adapter, test harness, compiler and
proof tools remain trusted. M57 still publishes without this extra check.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths oidcodec indexlookup frames addfile stagebatch batchcheck |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/batchcheck/check.sh negative
docker exec "$box" bash /rt/rattle/batchcheck/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|oidcodec|indexlookup|frames|addfile|stagebatch|batchcheck)/' evidence/batchcheck/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3700-add.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3703-add-magic-pathspec.sh` in the test directory.
The [check script](../../batchcheck/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This writes objects and stages files.
