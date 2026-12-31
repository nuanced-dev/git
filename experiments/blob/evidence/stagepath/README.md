# Stage one literal file or its deletion

A present regular 100644 file of at most 9,999 bytes takes the M37 blob
path, including an empty file. For a missing file require an actual match
in the supported snapshot. Remove that exact path and preserve every other
pair. Reject an absent untracked name. Never infer absence from failures
reading the index, writing objects, or opening a symlink.

Check against Git with literal pathspecs in private SHA-1 repositories.
Cover staged edits followed by deletion, recreation, binary names and
contents, foreign locks and stale snapshots. Require unchanged index bytes
on refusal. No directory pathspecs, filters, ignore rules or mode changes.

## Proof and results

Given a missing worktree path, the [kernel](../../stagepath/src/lib.rt)
succeeds exactly for a supported snapshot and supported name present in
that snapshot. It returns M55's exact ordered filter and strictly fewer
entries. The [first attempt](count.log) lacked an explicit upper bound
on the filtered length. Induction on the retained count closes that
[proof](build.log). The [negative control](negative.log) caught acceptance
of an absent untracked name.

The [checked run](checked.log) matched all eight tested executable copies
to full verdicts and records 115 source inputs. The [test](../../stagepath/test.py)
compared Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 on independent indexes.
All eight staged listings and tree IDs matched. The absent untracked name
matched exit 128 and empty stdout. Seven unsupported cases failed closed.
Stale and locked writes preserved the competing state. The [upstream run](upstream.log)
on Git passed 58 tests and skipped six for filesystem or permission prerequisites.
See the [24-second demo](demo.mp4).

## Boundary

The [driver](../../stagepath/stage.py) trusts the worktree observation
and dispatch. Only missing path components during descriptor-relative
opens select deletion. Existing files use M37 framing and M36 staging.
The Rust packet boundary, Python, filesystem, SHA-1, zlib, build and proof
tools remain trusted. Use stable private case-sensitive repositories with
cooperative writers and M55 index restrictions. A failed add can leave
an unreachable blob. Diagnostic text and general pathspecs are outside
scope. The test compares stdout and exit status for the supported commands.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile indexremove stagepath |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/stagepath/check.sh negative
docker exec "$box" bash /rt/rattle/stagepath/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|indexremove|stagepath)/' evidence/stagepath/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3700-add.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3703-add-magic-pathspec.sh` in the test directory.
The [check script](../../stagepath/check.sh) assembles sibling
packages, copies the tested binaries and runs the temporary repository test.
Use only disposable repositories. This writes objects and stages files.
