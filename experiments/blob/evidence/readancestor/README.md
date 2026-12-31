# M73 · Recover a fresh index from a first-parent ancestor

For `read-tree HEAD~N` with canonical decimal N from 0 through 31, require exactly N first-parent hops from the supplied tip. The target loose frame must agree with the selected ID and decode as a supported commit. Return its exact tree ID. A different valid commit must fail even when its frame and digest agree.

Compare independently populated indexes and tree IDs against Git, including a merge with different parent trees. Require an absent destination index and preserve worktree edits and foreign locks.

## Scope and trust

[The selector](../../readancestor/src/lib.rt) proves acceptance exactly for the [specified relation](../../readancestor/specs/Lib.antt) and returns the frame's canonical tree ID on success. It joins M64 prefix validation and M71 frame selection by comparing the chosen ID line with the target ID line. [Removing that comparison](negative.log) breaks the theorem. The [initial CLI build](build.log) left a buffer obligation open. A [fixed allocation wrapper](wrapper.log) supplies the required sizes.

The [host](../../readancestor/recover.py) parses decimal syntax, resolves HEAD, reads loose objects and computes the digest over the inflated target. The proof assumes the supplied prefix bodies correspond to their IDs and the digest is computed correctly. It trusts Rust packet framing, the Rattle toolchain and specifications, Python orchestration, hashlib, zlib and the filesystem. Use stable private SHA-1 repositories with supported loose commits, no replacements or grafts and the [M70 tree and installation restrictions](../readtree/README.md).

## Evidence

The [test](../../readancestor/test.py) uses disposable repositories and Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2`. All 46 [upstream tests](upstream.log) passed.

In the [checked run](checked.log), all ten tested executables matched their verdicts. All 157 package input hashes matched locally, including 148 checked against the public parent. Six stage listings and tree IDs matched Git across attached, merge and detached histories. Both implementations returned 128 for unborn HEAD and a request past the root.

The checker rejected eight altered inputs, including a valid second-parent commit supplied for a first-parent request. Six unsupported selectors failed. Missing, damaged and substituted objects left the index absent. Worktree edits, existing indexes and a foreign lock survived.

[Watch the 24-second test recap](demo.mp4).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall frames unframe loosepath looseread trees oidcodec listtree treefiles addfile readtree commits commitlink directref headref rebuild ancestor readhead readancestor |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/readancestor/check.sh negative
docker exec "$box" bash /rt/rattle/readancestor/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|frames|unframe|loosepath|looseread|trees|oidcodec|listtree|treefiles|addfile|readtree|commits|commitlink|directref|headref|rebuild|ancestor|readhead|readancestor)/' evidence/readancestor/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh` in the test directory.
The [check script](../../readancestor/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This creates private test repositories and installs temporary indexes.
