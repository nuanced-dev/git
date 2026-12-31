# M154 · List a complete earlier snapshot

Run from a private repository root with the checked executables and adapters from the replay.

```bash
python3 /path/to/recursivetree/cli.py ls-tree -rz HEAD~1
```

The [test](../../recursivetree/test.py) places the public experiments subtree from `cf39e2b2df82a5c4e0d4a7eb9f9d22955f67681a` at the first parent of a disposable merge. The [24-second recap](demo.mp4) presents the [recorded results](checked.log) at edited timing. Git creates the history and unpacks the objects. The candidate runs with Git removed from PATH.

| Revision | Contents | Files | Output bytes |
| --- | --- | ---: | ---: |
| HEAD | Repeated subtree, tabs, newline and non-UTF-8 names | 4 | 233 |
| HEAD~1 | Public experiments | 2,147 | 181,780 |
| HEAD~2 | Decoder package | 14 | 908 |
| HEAD~3 | Empty tree | 0 | 0 |

All four outputs matched pinned Git byte for byte. Both rejected HEAD~4. A missing or altered late subtree produced no partial output. An executable mode accepted by Git was refused under the narrower profile.

## Proof and trust

Given a 20-byte ID and an exact output buffer, the [kernel](../../recursivetree/src/lib.rt) proves the [row format](../../recursivetree/specs/Lib.antt) including the mode, object type, hex ID, tab, supplied prefix, raw name and NUL. Replacing the tab with a space [failed verification](negative.log). The driver calls the loose frame checker and tree decoder for each directory. M149 selects the root from an attached first-parent history.

The [host](../../recursivetree/cli.py) still controls recursion, prefix selection, ordering, completeness and buffering. Trust includes packet conversion, stable filesystem observations, SHA-1, zlib, the toolchain and specifications. The branch recheck is not atomic. The [role regressions](../../fixedroles/test.py) remain separate.

Supported inputs use loose SHA-1 objects, ordinary files and directories, HEAD or canonical HEAD~0 through HEAD~31, at most 16 levels, 4,096 tree visits, 4,095 prefix bytes and 16 MiB of output. Tree and commit bodies are limited to 9,999 bytes. Listing does not read blob contents. Packed storage and a proof of complete traversal remain open.

Three executables matched their verdicts. All 103 source hashes matched the workspace. The [upstream ls-tree suites](upstream.log) on Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed 126 cases with one known breakage for negated pathspecs.

## Replay

Use a disposable container prepared with [setup.sh](../../setup.sh) and [reference.sh](../../reference.sh). Run from the repository root with BOX set to the container name. The pack includes the selected subtree and its descendants only. On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
tree=$(git rev-parse cf39e2b2df82a5c4e0d4a7eb9f9d22955f67681a:experiments)
test "$tree" = 411c67b884274da4d2c5e27aa34fe3b852918eab
pack=$(mktemp)
echo "$tree" | git pack-objects --stdout --revs >"$pack"
cd experiments/blob
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$BOX" tar xf -
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread trees listtree oidcodec treepath largeblob loosewrite largewrite \
  showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite \
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/recursivetree/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/recursivetree/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t310[0-5]-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
