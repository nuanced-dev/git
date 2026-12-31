# M169 · Report added and removed files in status

From a stable private repository with the checked tools, run

```bash
python3 /path/to/bigchanges/cli.py --literal-pathspecs status --porcelain=v1 -z --untracked-files=no --no-renames -- blob/bigadd/src/lib.rt blob/trees/src/lib.rt
```

Supply one or more literal file paths tracked at HEAD or in the index. The first column compares HEAD to the index. The second compares the index to the working file. Removing a path from the index leaves its working copy untracked. With untracked reporting disabled, that path gets a staged deletion and a blank second column.

## Proof and trust

The [contract](../../bigchanges/specs/Lib.antt) permits an empty HEAD or index ID to indicate absence. Both cannot be empty. A staged deletion requires an empty staged payload and no working observation. With path length plus four bytes of space, the [kernel](../../bigchanges/src/lib.rt) proves the allowed inputs, both status columns, suppression of clean rows and the exact NUL-terminated changed row. The [negative control](negative.log) changes the rendered deletion to a modification and fails verification.

The [adapter](../../bigchanges/cli.py) obtains a complete [HEAD listing](../recursivetree/README.md) and a [stage-zero listing](../bigstage/README.md). For indexed files it loads the staged blob and observes the working copy. It buffers all rows until the index, working observations and attached tip are rechecked. The host handles traversal, completeness, path selection, ordering, deduplication, packet framing and associating IDs with bytes. We trust stable filesystem observations, SHA-1, compression, the specifications and toolchain. Rechecks cannot provide an atomic snapshot.

The profile covers ordinary files with raw contents through 99,999 bytes in the loose SHA-1 profile. Directory pathspecs, untracked discovery, renames, mode changes, submodules, filters and conflicts remain outside this command. [M140 regressions](../../fixedroles/test.py) remain separate.

## Results

The [test](../../bigchanges/test.py) uses the public experiments snapshot in a disposable repository. It stages three Git Verified source files and removes the decoder from the index while keeping its edited working copy. The candidate runs without Git on PATH. Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 receives a separate copy of the index. See the [recorded run](checked.log) and [edited 24-second recap](demo.mp4).

Eight arguments selected six unique paths in the 2,351-entry index. The clean build file produced no row. The five changed rows matched Git in path order, including all 131 bytes. The added files covered an unchanged working copy, a subsequent edit and a subsequent deletion. The decoder showed only a staged deletion. The working edit to main.rs appeared in the second column.

The run preserved the index and working files. Both slots absent, a contradictory deletion observation, a late symlink and a damaged HEAD tree all failed without partial output. All 14 executable verdicts matched and 246 source hash checks passed. The [upstream status suite](upstream.log) recorded 121 passes and ten skips.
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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/bigchanges/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/bigchanges/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
