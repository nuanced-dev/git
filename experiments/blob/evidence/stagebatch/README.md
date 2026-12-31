# Stage multiple literal paths in one index transaction

Accept a request exactly when it contains 1 to 16 M37 literal paths,
all distinct and with no file also serving as another path’s directory.
Check all pairs in either argument order. Preserve raw names.

Build the next snapshot privately in argument order. Publish once through
M34 after all steps succeed. A failed preparation must preserve the original
index. A stale request must preserve the competing writer’s state. Loose
blobs may remain. Compare Git on mixed additions, edits and deletions,
including raw names and the package’s own source files. Challenge late
failure, duplicate names, conflicts, unsupported files and contention.

## Results and trust boundary

The [Rattle build](build.log) proves the [validator](../../stagebatch/src/lib.rt)
terminates and accepts exactly the typed requests in the [specification](../../stagebatch/specs/Lib.antt).
It checks every path against every later path in both prefix directions.
The [negative control](negative.log) caught removing the equality test.

The [checked run](checked.log) matches nine tested executables to their
verdicts and records 122 inputs. The [differential test](../../stagebatch/test.py)
matched stdout, exit status, staged listings and tree IDs against Git
dec13ab65fd1479d0d70a320aeac692fd289dcf2 for four successful batches.
A late missing untracked path matched exit 128 and empty stdout.
Nine malformed or excluded requests failed validation. A late symlink,
a held lock and a 129th entry preserved the original index. A concurrent
Git update won and survived the stale installation attempt. Git passed
58 [upstream tests](upstream.log) with six prerequisite skips.
Watch the [24-second results demo](demo.mp4).

The [Python driver](../../stagebatch/batch.py) chooses M36 insertion or
M56 removal for each observed path and calls M34 once. Composition,
packet handling, filesystem observations, atomic rename, locking,
hashlib, zlib and the verification toolchain remain trusted. A failure
after rename can report a durability error with the new index visible.
Use a stable private case-sensitive SHA-1 worktree and cooperative writers.
M56 restrictions apply at each step, including the 128-entry intermediate
limit. Duplicates and directory requests are profile exclusions.
There is no filter, ignore, executable mode or recursive pathspec support.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile indexremove stagepath stagebatch |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/stagebatch/check.sh negative
docker exec "$box" bash /rt/rattle/stagebatch/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|indexremove|stagepath|stagebatch)/' evidence/stagebatch/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3700-add.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3703-add-magic-pathspec.sh` in the test directory.
The [check script](../../stagebatch/check.sh) assembles sibling
packages, copies the tested binaries and runs the temporary repository test.
Use only disposable repositories. This writes objects and stages files.
