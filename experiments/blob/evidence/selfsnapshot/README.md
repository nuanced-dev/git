# Milestone 42 · commit and recover the verifier's own source

In a disposable standalone SHA-1 repository, stage this package's
source files, write a nested tree and create a root and a child commit.
Read the commits back and check the requested tree, exact optional
first parent and absence of a second parent. Prove the [acceptance
condition](../../selfsnapshot/specs/Lib.antt) in both directions.

Require the candidate alone to stage, write and retrieve the snapshots
after repository initialization. Compare the complete reachable object
graph with an independent Git repository, recover every staged byte,
leave a later worktree edit unstaged and check strict fsck. Keep HEAD
unchanged and create no refs. Challenge wrong trees, missing or extra
parents, unsupported bodies and incorrect object types.

## Proof and scope

Given 9,999 scratch bytes, the [kernel](../../selfsnapshot/src/lib.rt)
accepts exactly a commit tag with a canonical supported body, the requested
tree and optional first parent, and no second parent. This compares links
on readback. It does not establish reachability, authorship, message
equality or the correctness of the entire pipeline. The [optimized
build](build.log) passed. Comparing the decoded parent with itself
[failed the proof](negative.log).

The [test](../../selfsnapshot/test.py) runs [literal staging](../addfile/README.md)
and a [driver](../../selfsnapshot/run.py) that uses [nested trees](../nestedtree/README.md)
and [fixed-identity commit creation](../makecommit/README.md).
It invokes [file recovery](../showfile/README.md) on the resulting
commits. Candidate subprocesses run with an empty command search
location. Git initializes both repositories, builds the reference
history and inspects the results. The host adapters, operation order,
filesystem, SHA-1, compression, proof toolchain and specifications
remain trusted. This is a bounded source rehearsal. Building from the
recovered files, repository initialization, branch publication and
hosting the full Git source remain outside it.

## Results

The [checked run](checked.log) matched 16 tested executable copies to
their full verdicts. All 166 package hashes matched the checkout, with
157 dependency inputs independently compared against the public parent
`2609b4e778516c45925a32ff2d3a116fb7ad0b77`.

Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` produced the same
root and child IDs and staged listings. Every reachable object matched
on ID, type and body. The root contained four files and reached ten
objects. The child contained all nine files in the verifier package and
reached 18 objects. All 14 file reads matched, including a second read
of the original kernel after an unstaged edit. Nine invalid inputs were
refused. Strict fsck passed with the child as tip. HEAD was unchanged
and no refs were created.

The [upstream baseline](upstream.log) passed 32 tests across t1100,
t1010 and t7007. The [24-second demo](demo.mp4) shows the source
snapshots, negative control and recovery checks.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/selfsnapshot/check.sh negative
docker exec "$box" bash /rt/rattle/selfsnapshot/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot)/' evidence/selfsnapshot/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1100-commit-tree-options.sh` in the test directory.
Repeat with t1010-mktree.sh and t7007-show.sh.
The [check script](../../selfsnapshot/check.sh) assembles sibling
packages, copies the tested binaries and runs the two-repository test.
Use only disposable repositories. This writes objects and stages files.
