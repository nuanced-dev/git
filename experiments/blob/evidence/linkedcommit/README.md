# M209 · Create a child commit from a linked index

[Watch the walkthrough](demo.mp4) · [Build and comparisons](checked.log) · [Test](../../linkedcommit/test.py)

The [adapter](../../linkedcommit/cli.py) takes an expected parent ID and `-m MESSAGE`. M202 resolves the linked HEAD and M208 writes the staged tree. The [kernel](../../linkedcommit/src/lib.rt) decodes the supplied revision line and checks the expected parent against it. The [contract](../../linkedcommit/specs/Lib.antt) requires the exact single-parent commit body for the supplied tree line, identity and finished message. The [negative control](negative.log) removes the parent equality check and leaves the theorem open.

The host supplies a stable private sibling layout, loose SHA-1 object and ref reads, filesystem observations, SHA-1, compression, process wiring, directory grouping, batch coverage and object installation. The adapter rechecks the resolved revision and shared store before installing the commit. It assumes no concurrent changes. A failed operation may leave unreferenced objects. The executable uses a fixed test identity and timestamp, one UTF-8 message and a bounded unsigned commit. M208’s tree and stage-zero index limits apply. The test uses public experiments subtrees in disposable history. Git receives a separate index and object store copied before the candidate creates its tree and child.

Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` independently produced the same 219-byte commit body and ID `74110dcf52c5491e4d0a67ff8f1c8fe452c2bddd` with parent `9f9b02ea22ce1267ae8fa3bc24392dd60de1ec46`. The 2,349-path tree contained the 11,284-byte staged decoder. Only that path differed from the parent. Strict fsck passed. Refs, all three indexes and the 11,295-byte working edit stayed unchanged.

All eighteen executables matched their verdicts. The log records 400 hashes. The adapter rejected a stale parent and the executable refused malformed revision lines. The [upstream Git tests](upstream.log) passed 83 cases and skipped six for filesystem and permission prerequisites.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedwrite linkedcommit |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedcommit/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedcommit/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t1100-*sh t3100-*sh t3700-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
