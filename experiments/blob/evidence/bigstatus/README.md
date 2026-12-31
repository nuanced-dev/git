# M168 · Report staged and working changes together

From the root of a stable private repository with the checked tools, run

```bash
python3 /path/to/bigstatus/cli.py --literal-pathspecs status --porcelain=v1 -z --untracked-files=no -- blob/trees/src/lib.rt
```

The first column compares the HEAD and index object IDs. The second compares staged content with the working file. A clean file produces no output. For a change, the two columns precede a space, the literal path and a NUL byte.

## Proof and trust

Given a buffer of path length plus four, the [kernel](../../bigstatus/src/lib.rt) combines the [staged ID comparison](../../stagediff/src/lib.rt), [working comparison](../../bigwork/src/lib.rt) and [porcelain formatter](../../pathstatus/src/lib.rt). The [contract](../../bigstatus/specs/Lib.antt) specifies accepted inputs, both column values, clean suppression and the exact bytes of an emitted row. Swapping the columns [failed verification](negative.log).

The [adapter](../../bigstatus/cli.py) resolves the attached HEAD path, reads the stage-zero listing and loose blob, and observes the working file. It checks for changed observations before printing. We trust the host to select the same path throughout, associate staged bytes with the supplied ID, frame inputs and report filesystem observations. The proof assumes the specifications and toolchain, stable inputs, SHA-1 and zlib. Rechecking does not give an atomic snapshot.

This supports one ordinary path present at both HEAD and stage zero, with no filters, mode changes or submodules. The [M157 index profile](../bigstage/README.md) and 99,999-byte staged and working limits apply. Staged additions and removals, untracked discovery and a whole-repository scan remain open for this adapter. [M140 regressions](../../fixedroles/test.py) remain separate.

## Results

The [test](../../bigstatus/test.py) uses a disposable 2,349-entry experiments index and its 11,268-byte decoder. Pinned Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 receives a fresh copy of the staged index for each comparison. Git Verified runs without Git on PATH. See the [recorded run](checked.log) and [edited 24-second recap](demo.mp4).

All nine comparisons matched Git exactly. Clean produced zero bytes. Each change produced 25 bytes, including the terminating NUL.

| Observation | Staged | Working |
| --- | --- | --- |
| Last-byte change or appended edit | unchanged | M |
| Missing before staging | unchanged | D |
| Edit staged | M | unchanged |
| Restored HEAD bytes, empty file or 99,999-byte binary after staging | M | M |
| Deleted after staging | M | D |

The command preserved the index and working bytes. It refused a symlink, oversized content, executable mode, traversal, damaged index checksum and mismatched loose blob. All 13 executables matched their verdicts. All 235 source hash checks passed. The [upstream status suite](upstream.log) recorded 121 passes and ten skips.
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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigstatus |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/bigstatus/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/bigstatus/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
