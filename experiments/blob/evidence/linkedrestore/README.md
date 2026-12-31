# M207 · Unstage a linked decoder edit

[Watch the walkthrough](demo.mp4) · [Build and comparisons](checked.log) · [Test](../../linkedrestore/test.py)

The [adapter](../../linkedrestore/cli.py) runs `--literal-pathspecs restore --staged -- blob/trees/src/lib.rt` in a disposable review checkout. It uses M206 for linked index destinations and M203 for the root tree. The [kernel](../../linkedrestore/src/lib.rt) checks that M204’s root request names the same path as M159’s replacement. The [contract](../../linkedrestore/specs/Lib.antt) requires every matching row in a batch to carry the decoded supplied ID and every other row to keep its ID. M186 checks the stat record choice and M183 audits the proposed index. Omitting the root request check leaves the [negative control](negative.log) theorem open.

The host supplies a stable private sibling layout, filesystem and lock operations, SHA-1, zlib, process wiring, path traversal, target presence and batch coverage. It passes the ID returned by the checked tree walker to each batch. This profile covers one regular file tracked at both HEAD and stage zero, loose objects and refs, and a v2 index up to 1 MiB. It drops the optional length-checked TREE cache and rejects unsupported extensions and ambiguous reused timestamps. Concurrent writers and crash recovery are outside scope. Git creates disposable history from public experiments subtrees and supplies the oracle.

M206 staged an 11,284-byte decoder, then the test extended the working file to 11,295 bytes. Unstaging restored the 11,268-byte HEAD version in the index while preserving the entire working edit. Both the initial restore and a repeat matched Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` on all 2,349 complete records, staged listings, clean cached diffs and modified working diffs. The primary and detached indexes remained unchanged.

All sixteen executables matched their verdicts. The log records 369 hashes. Tests refused a held lock, a sibling marker and mismatched ID, root, path and replacement bytes. All 69 [upstream tests](upstream.log) passed against pinned Git.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedrestore/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedrestore/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t2070-*sh t2072-*sh t1506-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
