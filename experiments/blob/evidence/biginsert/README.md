# M161 · Stage a new Git Verified source file

Run from a disposable repository root with a synthetic [M156 index](../bigindex/README.md) and the replay tools.

```bash
python3 /path/to/biginsert/cli.py --literal-pathspecs add -- blob/bigadd/src/lib.rt
```

The [comparison](../../biginsert/test.py) starts from 2,349 paths in an earlier public experiments snapshot and adds [M160’s actual source](../../bigadd/src/lib.rt). The test verifies that the path and loose object are absent, runs the candidate without Git on PATH and reads the staged blob before Git adds the file to a separate index. The [24-second recap](demo.mp4) presents the [recorded results](checked.log) at edited timing.

## Proof and trusted inputs

The [kernel](../../biginsert/src/lib.rt) checks the [insertion rule](../../biginsert/specs/Lib.antt) for each batch of at most 128 proposed entries. Every occurrence of the target must have the supplied 20-byte ID. Removing those occurrences must reproduce the entire corresponding old batch in order. With 100,010 scratch bytes, success also yields the canonical blob frame for the supplied regular file. Ignoring the inserted ID [failed verification](negative.log).

The batch rule alone allows zero or multiple occurrences. The [adapter](../../biginsert/cli.py) takes the insertion path only for an absent name, adds one entry, sorts and checks the full proposal through M156, which rejects duplicates and file-directory conflicts. Existing names use [M160](../bigadd/README.md). We trust the host to cover every batch, check the frame digest, install and read back the object, and lock and rename the index in a stable private directory. We also trust packet handling, SHA-1, zlib, the specifications and toolchain. A late failure can leave an unreferenced object. [Earlier role regressions](../../fixedroles/test.py) remain separate.

This profile covers literal raw regular files through 99,999 bytes, mode 100644, with no filtering, conversion or ignore rules. It requires an extensionless synthetic SHA-1 version 2 index up to 1 MiB. General index metadata and removal of a staged path remain open.

## Results

The new 927-byte file produced blob `f7349deb75ab9b816df8337488f2318fdf07ad86`, the same ID as the source in M160. All 191,926 bytes of the 2,350-path listing matched Git dec13ab65fd1479d0d70a320aeac692fd289dcf2. The cached diff reported one addition. Git wrote tree `d03f27217530b3b5cc6cc5c51ce13a7cf3ed8b0d` from both indexes. The tracked decoder edit and restoration also matched Git, including exact recovery of the original synthetic index.

A file-directory collision left the index unchanged. The checker refused a wrong ID, omission, reorder, unrelated edit and extra path. All 11 tested executables matched their verdicts. The 214 source hash checks covered 213 distinct files because the M160 kernel also served as test input. The [upstream Git suites](upstream.log) passed 69 cases and skipped six for permission and case-sensitivity prerequisites.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/biginsert/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/biginsert/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t3700-*sh t3703-*sh t3704-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
