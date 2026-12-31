# Milestone 46 · rebuild from the candidate's own history

Start in a private empty directory. Use candidate commands to initialize
a repository, stage this verifier package, publish a root and child,
and recover the final source through HEAD. Compare both histories with
an independent Git repository. Prove the [manifest check](../../rebuild/specs/Lib.antt)
accepts exactly a nonempty, bounded, strictly sorted input manifest
and an identical recovered sequence of paths and contents.

Build the recovered package under a fresh Bazel label with the same
Rattle toolchain and dependencies. Compare both executables with their
respective full verdicts. Exercise both on the recovered manifest and
challenge missing, reordered, renamed and modified files before treating
the rehearsal as successful.

## Proof and trust

The [kernel](../../rebuild/src/lib.rt) compares typed lists. It accepts
1–128 entries with strictly increasing raw paths in the [bounded path
language](../showfile/README.md), contents of at most 9,999 bytes each,
and exact list equality. It compares every path and byte. This checks
the supplied manifest, so completeness of the original file inventory
and the association between paths and fetched bytes remain host duties.
The [optimized build](build.log) passed. Comparing each file with itself
[failed the proof](negative.log).

The [test](../../rebuild/test.py) uses a fixed list of this package's
eight files. It runs [initialization](../initrepo/README.md), staging,
[attached publication](../advance/README.md) and HEAD reads with the
candidate command search path set to an absent directory. Git builds
the independent history and inspects the results. An unstaged edit
changes the worktree kernel after staging. Before compiling anything
recovered, the host independently compares every file to its input.

Only this package is rebuilt. The Rattle compiler, Bazel, shared
dependencies, host adapters, filesystem, zlib and SHA-1 implementation
remain trusted. The temporary package has a new label in the existing
workspace. Dependency caches remain available. This exercise does not
build the compiler, regenerate every Git component or host the full
Git repository.

## Results

The [receipt](checked.log) matches 23 tested executable copies to their
verdicts. All 212 inputs matched the checkout. The 204 dependency files
also matched the public parent `8200a7aa6fd676f3c2383128817768f21ca0ac9b`.
The root's ten reachable objects and the child's 17 matched Git at
`dec13ab65fd1479d0d70a320aeac692fd289dcf2` on ID, type and contents.
Strict fsck passed. All eight recovered files matched.

The fresh package ran 16 build actions, including a new theorem and
verdict check. Its executable matched its own verdict byte for byte.
Both verifier builds accepted two valid cases and rejected eleven
challenges each. The [binary comparison](sections.log) found identical
machine code. The full executables differ in two fields, the build ID
and embedded source path. All other bytes matched. The random package
name makes the path specific to this run.

The [upstream baseline](upstream.log) passed 144 tests across t0001 and
t7007 with five skips. The [24-second demo](demo.mp4) shows selected
results from both builds.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo rebuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/rebuild/check.sh negative
docker exec "$box" bash /rt/rattle/rebuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|rebuild)/' evidence/rebuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t0001-init.sh` in the test directory.
Repeat with t7007-show.sh.
The [check script](../../rebuild/check.sh) assembles sibling
packages, copies the tested binaries and runs the two-repository test.
Use only disposable repositories. This writes objects, stages files and updates a branch.

For the optional binary comparison in the same container, substitute the
fresh package name printed by the test for RECOVERED. Compare before
Bazel removes the outputs.

```bash
cd /rt/rattle
d=$(mktemp -d)
for p in rebuild RECOVERED; do
    objcopy -O binary -j .text "bazel-bin/$p/candidate" "$d/$p"
    sha256sum "$d/$p"
done
cmp "$d/rebuild" "$d/RECOVERED"
cmp -l bazel-bin/{rebuild,RECOVERED}/candidate
```

The final command lists differing bytes and exits 1 when there are differences.
