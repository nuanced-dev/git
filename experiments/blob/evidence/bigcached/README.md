# M158 · Review staged experiments changes

Run from a private repository root with the replay binaries and adapters.

```bash
python3 /path/to/bigcached/cli.py diff --cached --no-renames --name-status -z HEAD~1
```

The [test](../../bigcached/test.py) compares the public experiments snapshots from [M156](../bigindex/README.md) in a disposable three-commit history. The candidate runs without Git on PATH. A [24-second recap](demo.mp4) shows the [recorded results](checked.log) at edited timing.

## What the proof covers

For each batch the [kernel](../../bigcached/src/lib.rt) checks the [exact stage-zero bytes](../../bigcached/specs/Lib.antt) against the new side of the [recursive comparison](../../recursivediff/specs/Lib.antt). The mode, hexadecimal ID, stage, raw path and NUL must match in order, with no trailing bytes. With 4,097 scratch bytes and at least 1,048,832 output bytes, success yields exactly the specified name-status stream. The driver splits the sorted union into groups of at most 128 paths.

An initial [missing brace](syntax.log) stopped compilation. After correction the [negative control](negative.log) failed on the proof obligation for ignoring a staged object ID. The [earlier role regressions](../../fixedroles/test.py) remain separate.

## Trust and limits

The [adapter](../../bigcached/cli.py) uses M154 tree traversal and M157 staged listings. We trust the specifications, toolchain, packet decoding, complete traversal and batch coverage, Python and Rust orchestration, SHA-1, zlib and stable filesystem observations. Rechecking the branch and staged listing cannot establish an atomic snapshot. The comparison uses IDs without reading blob contents.

This covers attached first-parent loose SHA-1 history and regular files in the M157 index profile up to 1 MiB. It reports additions, deletions and modifications without rename detection. Updating one path in these larger indexes remains open.

## Results

All six comparisons matched pinned Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 byte for byte. Against the parent, both Git and Git Verified indexes produced 495 bytes for 13 additions and two modifications. Reversing the snapshots yielded 13 deletions and two modifications. Comparing the same snapshot yielded no output. Comparisons against the empty snapshot covered 2,349 additions and 2,349 deletions in opposite directions.

The reader refused a damaged last record with a recomputed checksum without emitting partial output. The batch checker preserved a raw path with tab, newline and non-UTF-8 bytes and refused six changes to its staged row. All seven executables matched their verdicts, 178 source hashes matched the workspace and all 106 [upstream tests](upstream.log) passed.

## Replay

Use a disposable container prepared with [setup.sh](../../setup.sh) and [reference.sh](../../reference.sh). Run from the repository root with BOX set to the container name. The pack includes the two selected subtrees and their descendants only. On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
old=$(git rev-parse 85681139c748fa499b67e1d0273e31069a5d17de:experiments)
new=$(git rev-parse 2154dd44cabd8ca9b85c73841a7daae99fd03c9a:experiments)
test "$old" = a63b22ed16404665f01c5fb49c7b5c1249312f4c
test "$new" = d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983
pack=$(mktemp)
printf '%s\n' "$old" "$new" | git pack-objects --stdout --revs >"$pack"
cd experiments/blob
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$BOX" tar xf -
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread trees listtree oidcodec treepath largeblob loosewrite largewrite \
  showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite \
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/bigcached/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/bigcached/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t4000-*sh t4002-*sh t4044-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
