# M171 · List tracked files in selected directories

From the root of a stable disposable repository with the checked tools, list every staged name in the decoder package or include the mode, object ID and stage.

```bash
python3 /path/to/dirfiles/cli.py --literal-pathspecs ls-files -z -- blob/trees
python3 /path/to/dirfiles/cli.py --literal-pathspecs ls-files -sz -- blob/trees
```

## Proof and trust

The [specification](../../dirfiles/specs/Lib.antt) uses [M170](../dirstatus/README.md) for exact or slash-boundary selection. With space for the path plus one byte, the [kernel](../../dirfiles/src/lib.rt) proves it returns true exactly on selection, writes the original bytes followed by NUL on success and leaves the buffer unchanged otherwise. Substituting a newline [failed verification](negative.log).

The [driver](../../dirfiles/main.rs) loops over supplied names. The [adapter](../../dirfiles/cli.py) gets stage-zero records from [M157](../bigstage/README.md), strips one trailing slash to select descendants only, merges overlapping requests, sorts raw names and joins them with NUL or retrieves the corresponding full records. These steps, index coverage, checksum, filesystem, framing, specifications and toolchain are trusted. The theorem covers one query and name at a time.

This supports canonical root-relative literals up to 4,094 bytes after normalization, a 32 MiB query packet and the regular-file version 2 index profile up to 1 MiB. It excludes glob syntax, unmerged stages and submodules. [M140 regressions](../../fixedroles/test.py) remain separate.

## Comparison

The [test](../../dirfiles/test.py) starts from 2,349 public experiments entries, stages an edit and a removal, and inserts a decoder source and a sibling path. The adapter has no Git on PATH. Pinned Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 uses an independent copy of the index. See the [run log](checked.log), [upstream tests](upstream.log) and [edited 24-second recap](demo.mp4).

All 14 comparisons matched byte for byte with exit zero and an unchanged index. Both decoder spellings returned 14 names (323 bytes) or 14 stage records (1,023 bytes). The broader `blob` query returned 2,340 paths (74,230 or 191,230 bytes). Overlapping selections emitted each path once. The corrupt checksum produced exit 128 with no output. Raw byte and 4,094-byte boundary checks passed. All 15 executable copies matched their verdicts and all 15 upstream Git tests passed.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/dirfiles/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/dirfiles/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t3002-ls-files-dashpath.sh t3004-ls-files-basic.sh t3012-ls-files-dedup.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
