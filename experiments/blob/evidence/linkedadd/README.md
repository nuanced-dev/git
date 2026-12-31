# M206 · Stage a tracked edit in a linked worktree

[Watch the walkthrough](demo.mp4) · [Build and comparisons](checked.log) · [Test](../../linkedadd/test.py)

The [adapter](../../linkedadd/cli.py) runs `--literal-pathspecs add -- blob/trees/src/lib.rt` in a disposable linked checkout. The [kernel](../../linkedadd/src/lib.rt) checks the forward link, backlink and common directory with M198. Its [contract](../../linkedadd/specs/Lib.antt) requires the index and lock paths to equal the supplied administrative path followed by exactly `/index` and `/index.lock`. The adapter checks the destinations before locking and again before replacement. It reads the linked index, stages the blob in the shared store and uses M188 record checks and M183 decoding to audit the proposed index.

The [first negative run](first.log) also left two suffix equalities open. After adding [split and reassembly lemmas](../../linkedadd/proofs/Lib.antt), removing the lock check left only the intended [negative control](negative.log) failure.

Scope is one existing non-executable regular file up to 99,999 bytes in a stable private sibling layout with loose SHA-1 objects, no conversions and a regular stage-zero v2 index up to 1 MiB. The adapter drops the optional length-checked TREE cache and rejects other extensions and ambiguous unrelated timestamps. The host supplies expected paths, filesystem and lock operations, Linux stat packing, batch coverage, SHA-1, compression, process wiring and atomic replacement. The proof excludes concurrent writes and crash recovery. A failed installation can leave an unreferenced blob. Git creates disposable history from public experiments subtrees and supplies the oracle.

The [first executable run](attempt.log) stopped at the first add. The isolated harness omitted the loose-object helper that M143 calls to format its storage path. The corrected harness includes it. The tests reuse the verified binaries and compare the loose-object helper to its verdict and M205 hashes.

The edited decoder (11,284 bytes) and original source (11,268 bytes) both matched Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` across all 2,349 raw records, staged listings and cached name-status diffs. Git read back each staged file before running its own add on an alternate index. The primary and detached indexes remained byte-identical. A held lock, a sibling marker and cross-worktree index and lock names were refused.

All eleven executables matched their full verdicts. The log records 324 hashes. The [upstream Git tests](upstream.log) passed 81 cases and skipped six for filesystem and permission prerequisites.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedadd/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedadd/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t3700-*sh t3703-*sh t3704-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
