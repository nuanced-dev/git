# Tracked status before the first commit

Distinguish a canonical symbolic HEAD whose branch is absent from one
whose direct branch file exists. An empty or malformed file is an error.
A detached HEAD needs a canonical direct ID and no branch observation.
Reject every other combination. Supply observations from a stable private
files repository with no packed refs.

Before the first commit, a missing index means no tracked files. For an
existing index each path is an addition, with its worktree column determined
against staged bytes. Compare Git through the first commit and detachment.
Challenge broken refs, bad indexes and missing targets without partial output.

## Scope and trust

Run `python3 /path/to/unborn/status.py status --porcelain=v1 -z -uno --no-renames`
from the repository root with the sibling layout below. Use a stable private
SHA-1 repository like the [M45 initializer](../initrepo/README.md) creates.
The [M53 limits](../repostatus/README.md) still apply after the first commit.
Before that commit the index may be absent. If present it must pass the
same bounded v2 checks. Packed refs, linked worktrees, reftable, symbolic
branch chains and noncanonical branch names are outside the profile.

The [classifier](../../unborn/src/lib.rt) proves three exact cases for
supplied HEAD bytes, a presence bit and branch bytes. Zero means rejection.
The [driver](../../unborn/status.py) checks the reference layout and looks
up the decoded short name relative to an open heads directory. Missing
parent directories fail. Symlinks are never followed for the reference.
The proof assumes accurate observations. A syntactically valid ID can
still name a missing object, so existing tips go through M53 before any
output. Trust the specifications, Rattle toolchain, Python observation and
dispatch, packet framing, filesystem, zlib and hashing.

The [build](build.log) used O3 with fallback disabled. The [negative control](negative.log)
failed when a malformed existing branch was treated as unborn.

## Results

The [checked run](checked.log) matched all 16 tested executables to their
verdicts, 183 inputs to the checkout and 174 dependency inputs to the
published parent. The [test](../../unborn/test.py) compared seven states
against Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` with a separate
oracle index. Output bytes and exit codes matched from fresh initialization
through staging, the first commit and detachment. The original index
remained unchanged, including when absent.

Eleven invalid repository states and two inconsistent packets failed
without output. [Git t7508](upstream.log) passed 121 tests with ten skips.
The [24-second demo](demo.mp4) shows the first-commit transition.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexfile indexsnapshot frames unframe loosepath looseread indexencode indexsequence indexpaths oidcodec indexlookup trees commits commitlink listtree directref headref stagediff workdiff pathstatus trackedpaths treefiles listfiles initrepo repostatus unborn |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/unborn/check.sh negative
docker exec "$box" bash /rt/rattle/unborn/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexfile|indexsnapshot|frames|unframe|loosepath|looseread|indexencode|indexsequence|indexpaths|oidcodec|indexlookup|trees|commits|commitlink|listtree|directref|headref|stagediff|workdiff|pathstatus|trackedpaths|treefiles|listfiles|initrepo|repostatus|unborn)/' evidence/unborn/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t7508-status.sh` in the test directory.
The [check script](../../unborn/check.sh) assembles sibling
packages, copies the tested binaries and runs the temporary repository test.
Use only disposable repositories. This writes objects and stages files.
