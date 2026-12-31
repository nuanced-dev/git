# M195 · Include the attached branch in directory status

[Watch the walkthrough](demo.mp4) or inspect the [Git comparisons](checked.log) and [test](../../branchstatus/test.py).

The command is `git --literal-pathspecs status --porcelain=v1 -z --branch --no-renames -- blob/trees`. The disposable test repository uses public experiments snapshots, a Git-generated v2 index with 2,349 entries and a checkout of the decoder package plus one outside file. The reference is Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 with optional index refresh disabled.

## Proof and limits

The [implementation](../../branchstatus/src/lib.rt) uses the [branch tip check](../../branchtip/src/lib.rt) to require symbolic HEAD naming the supplied branch and a canonical loose ref naming the supplied tip. Given a buffer four bytes longer than the branch name, success writes the [exact header](../../branchstatus/specs/Lib.antt) with two hashes, space, raw name and NUL. Failure leaves the buffer unchanged. Replacing the second hash with a question mark [failed verification](negative.log).

The [adapter](../../branchstatus/cli.py) reads the tip from the same ref it checks. This checks format and agreement with the supplied bytes. It provides no independent freshness guarantee. The host obtains the directory report from [M194](../normalstatus/README.md), rechecks the snapshot and concatenates the header and report. It trusts stable private storage, snapshot reads, traversal, grouping, configuration, hashing, decompression and the verification toolchain.

Use simple lowercase branch names starting with a letter, followed by lowercase letters, digits or hyphens, up to 63 bytes total. The profile assumes an existing attached loose branch without upstream configuration or custom status settings. It inherits M194's regular-file directory bounds, loose SHA-1 objects and absence of ignore or filter rules. Detached and unborn branches are outside scope.

## Observed results

All six outputs matched pinned Git byte for byte. Each status call preserved the index and HEAD. Pointing HEAD at review-2 on the same commit changed only the header. All eight file rows stayed identical.

| State | Rows including header | Bytes |
| --- | ---: | ---: |
| Clean decoder directory on main | 1 | 8 |
| Before staging | 6 | 132 |
| After M192 staged the directory | 7 | 167 |
| Deleted play.py back on disk | 8 | 189 |
| New sibling in the staged directory | 9 | 220 |
| Same changes on review-2 | 9 | 224 |

The header executable refused a mismatched branch, a stale supplied ID, detached HEAD and a malformed ref. A symlink caused the adapter to refuse the operation without partial output. All 18 executables matched their verdicts and all 329 source hash checks passed. The separate [upstream Git tests](upstream.log) passed 121 cases and skipped 10.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd statinsert statall allstatus normalstatus branchstatus |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/branchstatus/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/branchstatus/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
