# M194 · Group new directories in default porcelain status

[Watch the walkthrough](demo.mp4) or inspect the [Git comparisons](checked.log) and [test](../../normalstatus/test.py).

The command is `git --literal-pathspecs status --porcelain=v1 -z --no-renames -- blob/trees`. The disposable repository uses public experiments snapshots, a Git-generated v2 index with 2,349 entries and a checkout of the 14 decoder files plus an outside file. The reference is Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 with optional index refresh disabled.

## Proof and limits

For each supplied directory name the [implementation](../../normalstatus/src/lib.rt) proves component selection and the [exact row](../../normalstatus/specs/Lib.antt) with two question marks, space, raw name, slash and NUL. The output buffer has five extra bytes and stays unchanged on exclusion. The [driver](../../normalstatus/main.rs) dispatches ordinary files to M193. Substituting a dot for the slash [failed verification](negative.log).

The [adapter](../../normalstatus/cli.py) groups an untracked name at the first directory below the query with no staged descendants. It trusts that decision, discovery, index membership, sorting and concatenation. It uses M170 for tracked rows. This requires one existing literal directory with staged descendants, up to 512 discovered entries, regular files, stable private storage, no ignore or filter rules, loose SHA-1 objects and an attached branch. Host I/O, hashing, decompression and the verification toolchain remain trusted.

The [first run](first.log) matched 17 executables to their verdicts. The command parser still counted the removed untracked-files option and returned a usage error in the symlink test. The corrected adapter reused the same checked binaries.

## Observed results

All five outputs matched Git byte for byte. Each status call preserved the index and HEAD.

| Working state | Rows | Bytes |
| --- | ---: | ---: |
| Outside changes only | 0 | 0 |
| Two new nested files grouped as `?? blob/trees/drafts/` alongside other changes | 5 | 124 |
| After M192 staged the directory | 6 | 159 |
| Deleted play.py back on disk | 7 | 181 |
| New drafts/deep/c.rt reported individually | 8 | 212 |

The adapter refused a symlink without partial output. Separate checks covered raw names and a sibling directory sharing the prefix. All 323 source hash checks matched. The [upstream Git tests](upstream.log) passed 121 cases and skipped 10.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd statinsert statall allstatus normalstatus |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/normalstatus/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/normalstatus/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
