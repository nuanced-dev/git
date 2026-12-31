# M230 · Check out all 2,349 files from a fresh linked index

[Walkthrough](demo.mp4) · [Test](../../linkedall/test.py) · [Comparison log](checked.log) · [Upstream tests](upstream.log)

The [adapter](../../linkedall/cli.py) runs `checkout-index -a` on the public experiments snapshot. Git prepares a disposable primary repository and two linked registrations without working files. M216 builds the attached index from HEAD. The candidate runs with Git off PATH, enumerates that index through M198 and reads loose bodies through M229. Git independently checks out a copy of the index under a separate prefix. Git also receives a copy for the diff check because it can refresh index metadata.

## Proof boundary

The [specification](../../linkedall/specs/Lib.antt) and [kernel](../../linkedall/src/lib.rt) cover one stage-zero regular file at a time. Given destination buffers matching the supplied path and body lengths, the kernel accepts exactly when the stage row matches the supplied path and object ID, the path is literal and the body fits the seven-digit limit. On success the output buffers equal the supplied path and body. Dropping the row check broke the intended [return goal](negative.log).

The host enumerates the rows and connects each object ID to its verified body. Filesystem operations, zlib, hashing and process wiring remain trusted. This profile uses a stable private linked directory, version 2 index up to 1 MiB, loose SHA-1 objects, ordinary 100644 entries and at most 64 MiB of combined contents. It assumes no filters, concurrent writers or case folding. The host checks destinations before loading objects and again before writing. It refuses occupied paths and creates files exclusively. A later I/O failure can leave a partial checkout. Directory permissions and timestamps are outside the comparison.

## Observed results

All 15 executables matched their verdicts byte for byte. The log records 407 SHA-256 hashes. The three upstream Git scripts recorded 22 passes and two skips. The separate differential test compares the candidate with Git.

All 2,349 files matched pinned Git by relative path, contents and file permission bits. The 36,863,141 bytes included 154 files above the earlier 99,999-byte reader limit. Git reported a clean checkout with `diff --quiet`. The candidate refused a symlink parent and an occupied path before writing. Repeating checkout left the files intact. The primary, attached and detached indexes remained byte-identical to their pre-checkout copies.

The executable also refused a wrong object ID, an invalid delimiter, a mismatched path and a reserved .git component.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow wideblob linkedall |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedall/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedall/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t2005-checkout-index-symlinks.sh t2006-checkout-index-basic.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
