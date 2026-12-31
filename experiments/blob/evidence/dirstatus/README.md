# M170 · Check status for a whole directory

From the root of a stable private repository with the checked tools, run

```bash
python3 /path/to/dirstatus/cli.py --literal-pathspecs status --porcelain=v1 -z --untracked-files=no --no-renames -- blob/trees
```

This reports staged and working changes to tracked files under the decoder directory. A trailing slash requests descendants only. A literal without that slash also matches an exact file. A query with no matches produces no output. Multiple requests can overlap.

## Proof and trust

The [specification](../../dirstatus/specs/Lib.antt) compares raw bytes until the query ends. An exact match then requires file selection to be enabled. A longer path must have a slash at that boundary. The [kernel](../../dirstatus/src/lib.rt) proves this decision for each supplied pair, decreasing the remaining query length at each recursive call. Accepting an arbitrary next byte [failed verification](negative.log).

The [adapter](../../dirstatus/cli.py) normalizes a single trailing slash, rejects empty and dot components, and supplies the union of the HEAD and stage-zero paths. The [driver](../../dirstatus/main.rs) checks one request against the batch and returns one selection byte per path. The host combines masks, deduplicates, sorts and reads observations for [M169](../bigchanges/README.md) to render each status row. Those host steps, complete traversal, packet framing, SHA-1, compression, filesystem observations, specifications and toolchain remain trusted. Rechecks assume a stable repository.

This covers canonical root-relative literals up to 4,094 bytes after normalization, with a 32 MiB selection packet limit and the ordinary loose SHA-1 file profile of M169. Untracked discovery, glob syntax, mode changes, renames, filters and submodules remain outside this command. [M140 regressions](../../fixedroles/test.py) remain separate.

## Comparison

The [test](../../dirstatus/test.py) uses a disposable copy of the public experiments tree. Git checks out all 14 decoder files from a 2,349-entry index. Git Verified stages a writer edit, removes a tracked script from the index, adds a source and stages another file under `blob/treesuffix`. The decoder has an unstaged edit. Git Verified runs without Git on PATH. Pinned Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 receives its own copy of the same index. See the [run log](checked.log) and [edited 24-second recap](demo.mp4).

All five queries matched Git byte for byte. Both directory spellings returned four changes in 94 bytes and excluded the staged sibling. Overlapping queries returned three rows in 72 bytes. Selecting the sibling itself returned one row in 30 bytes. The nonexistent prefix returned zero bytes. All 15 executables matched their verdicts. The [upstream tests](upstream.log) recorded 121 passes and 10 skips.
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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/dirstatus/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/dirstatus/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
