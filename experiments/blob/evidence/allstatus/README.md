# M193 · Include untracked files in directory status

[Watch the walkthrough](demo.mp4) or inspect the [Git comparisons](checked.log) and [test](../../allstatus/test.py).

`git --literal-pathspecs status --porcelain=v1 -z --untracked-files=all --no-renames -- blob/trees` matched Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 in a disposable history of public experiments snapshots. Git created the 2,349-entry v2 index with a TREE cache. Each status call preserved the index bytes and HEAD.

| State | Rows | Bytes |
| --- | ---: | ---: |
| Outside edit and untracked sibling | 0 | 0 |
| Decoder edit, deletion and two new files | 4 | 102 |
| After M192 stages the directory | 4 | 102 |
| Deleted play.py back on disk | 5 | 124 |

The last output contains both a staged deletion and an untracked entry for play.py. A name containing a tab and newline stayed intact. A separate check covered non-UTF-8 bytes. A symlink caused refusal without partial output.

## Proof and limits

For each supplied path, the [implementation](../../allstatus/src/lib.rt) proves component selection and the [exact row](../../allstatus/specs/Lib.antt) with two question marks, space, raw name and NUL. It leaves the buffer unchanged on exclusion. The caller checks capacity of path length plus four. An [incorrect marker](negative.log) failed verification.

The [adapter](../../allstatus/cli.py) uses M170 for tracked rows and M192 for bounded discovery. It trusts host enumeration, index membership subtraction, ordering, concatenation, stable filesystem observations, hashing, decompression and the toolchain. This covers one existing literal directory with regular files, no ignore or filter rules, loose SHA-1 objects and an attached private branch. Concurrent mutation, renames and general Git configuration remain outside scope.

The [first run](first.log) verified 17 executables before the harness called a helper from the wrong module. The corrected import reused the same binaries and verdicts. All 319 source hash checks matched. The separate [upstream Git tests](upstream.log) passed 121 cases and skipped 10.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd statinsert statall allstatus |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/allstatus/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/allstatus/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
