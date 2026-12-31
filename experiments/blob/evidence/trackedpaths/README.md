# Paths tracked in HEAD or the index

Merge two strictly increasing lists of raw paths in unsigned byte order.
Take the smaller head and advance that input. Equal heads emit one path
and advance both inputs. Exhaustion copies the other list. Use a recursion
budget covering both input lengths, including duplicate paths across lists.

Each side admits at most 128 paths in the M17 profile up to 4,094 bytes.
Reject invalid paths, duplicates within one list and unsorted inputs.
Compare with the independently sorted union of Git tree and index listings
including additions, deletions, shared names, prefix boundaries and raw bytes.

## Scope and trust

Run `python3 /path/to/trackedpaths/paths.py DIR TREE_ID` with the sibling
layout below. Supply the Git directory and a full lowercase loose tree ID.
The [driver](../../trackedpaths/paths.py) joins [M51 tree names](../treefiles/README.md)
and [M27 index names](../listfiles/README.md) in a stable private SHA-1
repository. Output contains each path once, terminated by NUL. A path
can name a file in one snapshot and be a directory prefix in the other.
This internal operation does not resolve HEAD or report change codes.

The [kernel](../../trackedpaths/src/lib.rt) checks both typed lists and
proves the used output prefix equals the [recursive specification](../../trackedpaths/specs/Lib.antt).
The initial budget of 256 covers two lists of 128. Every recursive call
decrements it and consumes at least one entry. Equal heads keep the left
entry. Only paths are used, with empty ID fields. The proof establishes
this recurrence. The independent comparison checks its set semantics.
Trust the specification and Rattle toolchain, CLI parsing and output,
Python orchestration and tree traversal, filesystem, hashlib and zlib.

## Review

The [first build](measure.log) omitted the definition of the termination
measure for copying a remaining list. Using its length fixed the
[build](build.log). The [negative control](negative.log) failed the merge
proof when equal heads advanced only the left input.

The [empty-tree counterexample](implicit.log) exposed a storage difference.
Git can return its empty tree ID from an empty index without a loose object.
The candidate requires the file. The [test](../../trackedpaths/test.py)
checks refusal when absent and writes the empty tree with Git before
comparing. No fallback to Git runs inside the candidate.

## Results

The [checked run](checked.log) matched all five tested executables to
their verdicts and 103 package inputs to the checkout. All 94 dependency
inputs matched the published parent. Seven comparisons matched the sorted
union of listings from Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2`,
including two alternating 128-path inputs producing 256 rows.

All 256 pairs of subsets of four names matched independent set union.
The candidate refused 16 invalid lists and a truncated index without
output. Git passed all 25 [upstream tests](upstream.log) in t3004 and
t3101. The [24-second demo](demo.mp4) shows the overlap and capacity checks.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexfile listfiles indexencode indexsequence indexpaths frames unframe loosepath looseread trees oidcodec listtree treefiles trackedpaths |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/trackedpaths/check.sh negative
docker exec "$box" bash /rt/rattle/trackedpaths/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexfile|listfiles|indexencode|indexsequence|indexpaths|frames|unframe|loosepath|looseread|trees|oidcodec|listtree|treefiles|trackedpaths)/' evidence/trackedpaths/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3004-ls-files-basic.sh` in the test directory. Repeat with t3101-ls-tree-dirname.sh.
The [check script](../../trackedpaths/check.sh) assembles sibling
packages, copies the tested binaries and runs the temporary repository test.
Use only disposable repositories. This writes objects and stages files.
