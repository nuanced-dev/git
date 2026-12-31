# M160 · Stage a working decoder edit

Run from a disposable repository root with a synthetic [M156 index](../bigindex/README.md) and the replay tools.

```bash
python3 /path/to/bigadd/cli.py --literal-pathspecs add -- blob/trees/src/lib.rt
```

The [comparison](../../bigadd/test.py) uses the full 2,349-entry public experiments snapshot. It edits the real tree decoder, stages it with Git absent from PATH and adds the original bytes again. Pinned Git uses a separate index in the same disposable repository. The test confirms the edited loose object was absent before staging and reads the candidate object through Git before the reference add. The [24-second recap](demo.mp4) presents the [recorded run](checked.log) at edited timing.

## Proof and trust

The [kernel](../../bigadd/src/lib.rt) combines the [working-file and replacement rules](../../bigadd/specs/Lib.antt). With 100,010 bytes of scratch space, success returns the canonical blob frame for the supplied file and checks a batch of up to 128 entries. Every path stays in position. Matching entries take the supplied ID and all other IDs stay unchanged. The [negative control](negative.log) failed verification when it substituted the original batch for the proposed one.

The [adapter](../../bigadd/cli.py) requires one tracked path, checks the SHA-1 of every returned frame, installs and reads back the loose object, then rechecks the working file before renaming the lock over the index. We trust the toolchain, specifications, SHA-1, zlib, file observations, packet handling, complete traversal and batching, and cooperative locking in a stable private directory. A late failure can leave an unreferenced object. These checks do not guarantee crash recovery or atomicity with concurrent working edits.

The profile covers raw non-executable regular files through 99,999 bytes, without filters or conversion, in a synthetic SHA-1 version 2 index through 1 MiB. Git records filesystem stat data, so the comparison uses staged content and tree IDs. Adding a previously untracked path and preserving arbitrary Git index metadata remain open. [Earlier role regressions](../../fixedroles/test.py) remain separate.

## Results

Git Verified wrote the edited 11,284-byte blob `fb85d01fc50959ff05bd8b35be70970ca4d97257`. Both adds matched Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 on staged blob content, 191,853 listing bytes, cached diff and tree ID. Git wrote tree `fca82baf81740f6941ec4d14f00fb0391ae33857` for the edit and `d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983` for the restored source. The original synthetic index was recovered byte for byte. Both operations preserved HEAD and the working bytes.

Seven unsupported file or index cases, four incorrect batches and one mismatched digest were refused. Ten executables matched their verdicts and 206 source hashes matched the workspace. The [upstream Git suites](upstream.log) passed 69 tests and skipped six for permission and case-sensitivity prerequisites.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/bigadd/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/bigadd/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t3700-*sh t3703-*sh t3704-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
