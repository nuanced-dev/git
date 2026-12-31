# M208 · Write a tree from a linked worktree

[Watch the walkthrough](demo.mp4) · [Build and comparisons](checked.log) · [Test](../../linkedwrite/test.py)

The [adapter](../../linkedwrite/cli.py) runs `write-tree` in a disposable linked checkout. The [kernel](../../linkedwrite/src/lib.rt) validates the two worktree links and common-directory record through M198. Its [contract](../../linkedwrite/specs/Lib.antt) binds the supplied administrative path to the common base plus `/worktrees/` and the checkout name. It requires the object directory to equal that same base plus `/objects`. The [negative control](negative.log) removes the object directory check and leaves the theorem open.

M206 reads the linked index. M164 checks observed loose object paths. M163 constructs each tree level, and the tree writer installs objects in the shared store. The host supplies a stable private sibling layout, expected paths, filesystem observations, batch coverage, directory grouping, sorting, SHA-1, zlib, process wiring and installation. Presence checks do not establish blob integrity. This profile covers regular stage-zero files in a bounded SHA-1 v2 index, up to 256 children per directory and 9,999 bytes per tree body. Concurrent writers and crash recovery are outside scope. A failed operation may leave loose trees. Git creates disposable history from public experiments subtrees and supplies the oracle.

M206 staged the 11,284-byte decoder before the working copy grew to 11,295 bytes. Git read all 11,284 staged bytes from the candidate tree before running its own write-tree on an alternate index. Both produced `787074aa96d401d13866cc9b79faf399a4e50131` for 2,349 paths. Only the decoder differed from HEAD. All three indexes and the working edit remained byte-identical.

All fifteen executables matched their verdicts. The log records 363 hashes. The adapter refused a missing staged object. The kernel refused incorrect shared base, prefix, checkout name and object store inputs. All 53 [upstream tests](upstream.log) passed against Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2`.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedwrite |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedwrite/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedwrite/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t0090-*sh t0093-*sh t1010-*sh t1012-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
