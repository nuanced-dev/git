# M114 · Staged paths and IDs match the tree

[Watch the 24-second recap](demo.mp4) · [Specification](../../treeindex/specs/Lib.antt) · [Checker](../../treeindex/src/lib.rt)

Swapping two blob IDs preserves path order but changes the files that would be checked out. The [test](../../treeindex/test.py) tries this swap in the staged list alone and then changes the proposed file snapshot to match it. The second proposal still disagrees with the tree frames.

## Proof and trust

With the declared buffer capacities, the total checker accepts exactly when [M112](../indexabletree/README.md) validates the two-level snapshot, [M32](../indexpaths/README.md) validates the staged entries and both lists match in order and length. Each literal path must match byte for byte. The lowercase hexadecimal rendering of each raw 20-byte ID must equal the corresponding snapshot ID. The profile permits an empty root and up to 128 regular files. It excludes empty child directories.

The proof covers typed inputs. Host file reads, decompression, digest computation, packet handling, listing output and the toolchain remain trusted. This step checks references without reading blob bodies or installing an index. The Git comparisons exercise those listing semantics in disposable repositories.

## Results

The [optimized build](build.log) passed. Removing the ID comparison [failed the proof](negative.log). The [checked run](checked.log) matched both tested executables to their verdicts byte for byte. All 122 local input hashes matched, including 113 checked against the queued parent.

Seven listings matched Git after `read-tree` and `ls-files --stage -z`, including raw names, shared subtrees and 128 paths. Rebuilding from file rows alone also reproduced each tree ID. The checker refused ten altered staged lists, ten coordinated snapshot changes and five trees with empty child directories. The adapter refused 129 files, a third level and a corrupt final subtree without emitting a partial listing. Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed [126 upstream tests](upstream.log).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck twolevel indexabletree indexpaths addfile indexsequence indexencode indexrecords indexheader indexentry treeindex |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/treeindex/check.sh negative
docker exec "$box" bash /rt/rattle/treeindex/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck|twolevel|indexabletree|indexpaths|addfile|indexsequence|indexencode|indexrecords|indexheader|indexentry|treeindex)/' evidence/treeindex/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1014-read-tree-confusing.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3103-ls-tree-misc.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3104-ls-tree-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../treeindex/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
