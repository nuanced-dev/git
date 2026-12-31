# M166 · Advance the branch to the staged child

In a disposable private SHA-1 repository with loose refs and reflogs disabled, run `python3 /path/to/bigadvance/cli.py main PARENT -m MESSAGE` with the checked tools. Supply the expected current full ID. This writes the staged tree once, creates a child with the fixed [M165 identity and timestamp](../../bigcommit/main.rs), reads the child back and conditionally replaces the loose branch file. It prints the child ID on success.

The [test](../../bigadvance/test.py) starts from a disposable commit of the public experiments tree, creates the full index, and adds `blob/bigadd/src/lib.rt`. A second branch starts at the same parent. The candidate runs without Git on PATH. In a separate copy, pinned Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 runs write-tree, commit-tree and update-ref with the expected old ID. See the [recorded run](checked.log) and [edited 24-second recap](demo.mp4).

## Proof and trust

The [kernel](../../bigadvance/src/lib.rt) requires 9,999 scratch bytes and a 41-byte output buffer. Its [contract](../../bigadvance/specs/Lib.antt) checks that the observed attached branch names the expected parent, that the intended and retrieved commit bodies agree byte for byte, and that the proposed line passes the [M147 update checks](../../stagedbranch/specs/Lib.antt) for the same staged tree and sole parent. On success it returns the proposed ref line. Removing the body comparison [failed verification](negative.log).

The [adapter](../../bigadvance/cli.py) rechecks the branch observations and calls the [conditional loose ref writer](../../refupdate/update.py). The writer takes an exclusive lock, checks the expected old ID again and renames its lock into place. This assumes a stable HEAD, index and object store. The branch lock cannot make the entire operation atomic. Failure can leave unreachable objects, and an error syncing the directory can follow a successful rename. Packed refs, reflogs, hooks, arbitrary author settings and concurrent worktree changes remain outside the profile.

Trusted inputs include the host observations, packet assembly, filesystem behavior, SHA-1, compression, toolchain and specifications. [M164](../presenttree/README.md) checks loose object presence. Blob contents still depend on the object store. [Earlier role regressions](../../fixedroles/test.py) remain separate.

## Results

Only `main` moved. Both branch tips matched Git after the update. Git read the added source through `HEAD:blob/bigadd/src/lib.rt` byte for byte, and strict fsck passed. The index and working source stayed unchanged. The 217-byte commit body matched Git, and the diff contained exactly that one addition.

| Disposable repository | Object ID |
| --- | --- |
| Previous tip and unchanged second branch | `295f727d1d0158dc8eb48962bb90befc77e4084d` |
| Tree with 2,350 paths | `d03f27217530b3b5cc6cc5c51ce13a7cf3ed8b0d` |
| New main tip | `0a8b6edab771f43443e63127d07b98ea0036173a` |

The adapter preserved an existing lock and refused a wrong branch, stale parent, detached HEAD and replay of the old parent. The kernel refused an altered message and the wrong staged tree. All 20 executables matched their verdicts, and 281 source hash checks passed. The [upstream tests](upstream.log) recorded 369 passes and ten skips.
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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigadvance |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/bigadvance/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/bigadvance/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t1400-*sh t1100-*sh t3700-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
