# M167 · Compare a working file with the full index

From the root of a private loose SHA-1 repository, use the checked tools to run

```bash
python3 /path/to/bigwork/cli.py --literal-pathspecs diff --name-status -z -- blob/trees/src/lib.rt
```

One tracked ordinary file is supported. A clean file produces no output. Changed contents produce `M`, a NUL byte, the raw path and a final NUL. Deletion produces the same row with `D`. This compares the working file with its staged version even if HEAD holds different bytes.

## Proof and trust

The [kernel](../../bigwork/src/lib.rt) compares complete staged and working bytes through 99,999 bytes each. The [contract](../../bigwork/specs/Lib.antt) requires a literal path and an empty working payload for an absent file. With path length plus three bytes of output space, it proves the status and exact changed row. The [driver](../../bigwork/main.rs) suppresses output on clean status. Reporting a deletion as a modification [failed verification](negative.log).

The [adapter](../../bigwork/cli.py) selects a path from [M157](../bigstage/README.md), loads its loose blob through [M142](../largeblob/README.md), and reuses the [M160 file reader](../../bigadd/cli.py). The host supplies the staged lookup, presence observation and bytes. It rechecks the listing and working input before printing. This assumes stable files, raw content without attributes or filters, and trusted packet handling, SHA-1, zlib, filesystem, specifications and toolchain. Concurrent changes, untracked files, mode changes, submodules and multiple pathspecs are outside this operation. [M140 regressions](../../fixedroles/test.py) remain separate.

## Results

The [test](../../bigwork/test.py) uses the 11,268-byte decoder in a disposable 2,349-entry experiments snapshot. Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 receives a fresh index copy for every comparison. The candidate runs without Git on PATH. See the [run log](checked.log) and [edited 24-second recap](demo.mp4).

All eight comparisons matched Git byte for byte. The original and newly staged versions produced no output. A last-byte change, appended edit, return to the original HEAD bytes after staging, empty file and 99,999-byte binary file produced 24-byte modification rows. Removal produced a 24-byte deletion row. The diff left the index and working bytes intact.

The adapter refused symlinks, oversized or executable files, traversal, a damaged index checksum and an unrelated blob at the staged ID. All 12 executable verdicts matched, 218 source hash checks passed and all 104 [upstream Git tests](upstream.log) passed.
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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/bigwork/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/bigwork/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t4000-*sh t4002-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
