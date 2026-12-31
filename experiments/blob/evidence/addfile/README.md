# Milestone 37 · stage one literal worktree file

In a private standalone SHA-1 test repository, stage one named regular
file with Git mode 100644. Require a relative raw path of 1–16 components,
each 1–255 bytes, at most 4,094 bytes total. Reject empty, dot, dot-dot
and literal `.git` components and NUL. Permit 0–9,999 content bytes.
Prove exact path and file eligibility and the complete blob frame
against the [specification](../../addfile/specs/Lib.antt).

Compare the resulting object bytes, staged entries and tree with
`git --literal-pathspecs add -- PATH` where Git stages unmodified bytes.
Require that other staged content survives. Refuse symlinks, executable
files, invalid paths, conflicts and stale updates. This experiment assumes
a stable case-sensitive worktree without nested repositories, ignore rules,
attributes, filters or line-ending conversion. It supports neither
deletions nor path expansion.

## Review and results

The [kernel](../../addfile/src/lib.rt) proves the eligibility equivalence
and exact blob frame given adequate scratch and output buffers. The
[build](build.log) and [checked run](checked.log) cover seven executables
compared byte for byte with their verdicts. All 103 package input hashes
matched the checkout. Changing the size check to reject 9,999 bytes
[failed the proof](negative.log). We restored the original for testing.

The [differential test](../../addfile/test.py) used separate disposable
repositories and Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.
All eight staged listings, blob bodies and tree IDs matched, including
this kernel's 1,327 source bytes, a binary file under a non-UTF-8 name,
literal `:(glob)*` and `-A`, replacement and retry. An unrelated
unstaged edit stayed out. Twelve excluded inputs preserved the index.
A file/directory conflict and a foreign lock blocked staging. An
intervening Git update survived the attempted stale write.
The [upstream baseline](upstream.log) ran t3700 and t3703 against Git
with 58 passes and six prerequisite skips. The [24-second demo](demo.mp4)
shows selected results from the receipts.

## Trust boundary

The [host](../../addfile/add.py) snapshots the index, checks the path
before opening worktree components relative to directory descriptors
with symlink following disabled, and rejects nested .git markers and
any execute bit. It checks the framed digest against the loose writer's
ID before applying the [single-path update](../indexupdate/README.md)
under the [index lock](../indexinstall/README.md). Other staged IDs and
paths survive. The synthetic index drops stat data and TREE cache data.

This composition trusts the adapters, filesystem, cooperative locking,
SHA-1 implementation, compression, proof toolchain and specifications.
Use only a private, stable POSIX test repository within the stated
profile. The host does not interpret Git configuration or enforce
ignore rules. A failed update can leave an unreferenced blob. If directory
sync fails after rename, inspect the index before retrying.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/addfile/check.sh negative
docker exec "$box" bash /rt/rattle/addfile/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile)/' evidence/addfile/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3700-add.sh` in the test
directory. Repeat with t3703-add-magic-pathspec.sh. The script copies
the candidate programs and adapters into sibling package directories
inside a temporary directory. From a disposable repository root with
those binaries in place, invoke `python3 /path/to/addfile/add.py add -- FILE`.
This writes objects and replaces the index on success.
