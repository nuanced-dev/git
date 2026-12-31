# M172 · Export staged files from a list of names

From the root of a stable disposable repository with the checked tools and no existing `out`, export the staged decoder package while keeping local edits.

```bash
set -o pipefail
python3 /path/to/dirfiles/cli.py --literal-pathspecs ls-files -z -- blob/trees |
  python3 /path/to/dircheckout/cli.py checkout-index --prefix=out/ -z --stdin
```

## Proof and trust

For each input name, the [specification](../../dircheckout/specs/Lib.antt) requires equality with the supplied staged path, a NUL delimiter and [M151](../largecheckout/README.md) eligibility. Given space for four prefix bytes plus the path and an exact-size body buffer, the [kernel](../../dircheckout/src/lib.rt) proves acceptance exactly under these conditions. Success yields `out/` plus that path and the unchanged supplied body. Ignoring the requested name [failed verification](negative.log).

The [adapter](../../dircheckout/cli.py) reads up to 128 distinct names from [M171](../dirfiles/README.md), uses [M157](../bigstage/README.md) stage-zero records to resolve them, loads loose blobs with [M142](../largeblob/README.md) and rechecks the staged listing before creating files. Empty input does nothing. The host remains trusted for list coverage, delimiter splitting, lookup, path-to-ID association, packet framing, SHA-1, zlib and filesystem operations. The specifications and toolchain are trusted. [M140 regressions](../../fixedroles/test.py) remain separate.

Use a stable private case-sensitive filesystem. This covers regular files up to 99,999 bytes, paths up to 4,094 bytes within the literal profile and version 2 indexes up to 1 MiB. Existing output roots are refused. Files are created exclusively with private permissions. Write errors can leave partial output. Filters, symlinks, conflict stages and general checkout options are outside this profile.

## Comparison

The [test](../../dircheckout/test.py) uses a disposable copy of the public experiments subtree. From 2,349 paths it stages a writer edit, removes one script and adds two sources, leaving 2,350 entries. One addition is outside the decoder package. Git Verified runs without Git on PATH. Pinned Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 receives the same names and index after the candidate output is moved aside. The comparison covers paths and file bytes. See the [run log](checked.log), [upstream tests](upstream.log) and [edited 24-second recap](demo.mp4).

The 323-byte list produced 14 files totaling 43,320 bytes. All names and contents matched Git. The export used the 11,268-byte staged decoder and preserved the 11,283-byte working copy and the index. It included the staged addition and excluded the removal and sibling. A missing final path left no output directory. The candidate also refused a mismatched name, wrong delimiter, duplicate, empty name, excessive count, symlink and existing output. All 16 executables matched their verdicts. The upstream checkout-index suites recorded 10 passes and two filesystem-dependent skips.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/dircheckout/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/dircheckout/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2005-checkout-index-symlinks.sh t2006-checkout-index-basic.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
