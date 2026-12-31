# Milestone 44 · advance an attached branch from staged source

Given a stable symbolic HEAD and the named loose branch, require a
canonical supported commit for the requested staged tree. An absent
branch requires a root commit. An existing branch requires exactly one
parent equal to its observed ID. Require the proposed ID to differ from
the parent. Prove the [decision](../../advance/specs/Lib.antt) both ways
and the exact replacement line.

In disposable private SHA-1 repositories, compare the root and child
histories with Git and read staged source back through HEAD. Reject
detached HEAD, a different branch, incorrect links and a competing
branch update between checking and publication. Keep the symbolic
HEAD file unchanged. Apply the [loose update assumptions](../refupdate/README.md).

## Proof and trust

The [kernel](../../advance/src/lib.rt) combines the symbolic HEAD
decoder, [snapshot verifier](../selfsnapshot/README.md) and
[ref decision](../refupdate/README.md). With 9,999 scratch bytes
and 41 output bytes it checks the supplied observations and proves
the resulting canonical ref line. The [optimized build](build.log)
passed. Removing the branch comparison [failed the proof](negative.log).

The [host](../../advance/publish.py) writes a staged tree, creates a
commit with fixed test identities and reads that commit back by ID.
It checks the observed HEAD and branch, then asks the loose writer to
check the same old ID again under the branch lock. A failed publication
can leave loose objects. The protocol requires a stable symbolic HEAD
and stable index throughout. It does not lock HEAD or detect an ID
changing away and back. The association of supplied IDs with object
bytes, orchestration, packet adapters, filesystem, locking, zlib, SHA-1,
proof toolchain and specifications remain trusted.

Use only disposable repositories initialized with the files backend,
no hooks or packed refs and reflogs disabled. Git initializes both
repositories and supplies the independent reference and inspection
commands. The candidate uses its own staging, tree and commit writers,
branch update and HEAD file reader.

## Results

The [checked run](checked.log) compared 21 executable copies with their
full verdicts. All 199 input hashes matched the checkout. The 190
dependency files also matched the public parent
`0115ef6babd59c4fa74c2354db2777b9ff9bfdca`.

The [test](../../advance/test.py) created an attached root and child
using the package's own sources. All ten reachable objects at the root
and all 18 at the child matched Git at
`dec13ab65fd1479d0d70a320aeac692fd289dcf2` by ID, type and content.
Both staged listings and all 13 HEAD file reads matched, including the
kernel after an unstaged edit. Strict fsck passed with no explicit tip.

Stale tips, incorrect parents and trees, another branch and detached
HEAD were refused. An intervening Git update after the initial decision
survived the locked comparison. The [upstream baseline](upstream.log)
passed 45 tests across t1401 and t7007. The [24-second demo](demo.mp4)
shows both histories and the competing writer check.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/advance/check.sh negative
docker exec "$box" bash /rt/rattle/advance/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance)/' evidence/advance/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1401-symbolic-ref.sh` in the test directory.
Repeat with t7007-show.sh.
The [check script](../../advance/check.sh) assembles sibling
packages, copies the tested binaries and runs the two-repository test.
Use only disposable repositories. This writes objects, stages files and updates a branch.
