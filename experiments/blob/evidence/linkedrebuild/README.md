# M219 · Rebuild both tree tools from a checked linked checkout

[Walkthrough](demo.mp4) · [Build and comparisons](checked.log) · [Test](../../linkedrebuild/test.py) · [Upstream tests](upstream.log)

The linked review worktree starts without an index or working files. M216 reads the tip tree into a private index, M218 selects the decoder package with `ls-files -z -- blob/trees`, and M217 consumes those names with `checkout-index -z --stdin`. Git is off PATH for these operations. The build uses a fresh package directory copied from the working paths. Git creates the disposable history and worktree layout and provides independent comparisons.

The [contract](../../linkedrebuild/specs/Lib.antt) and [kernel](../../linkedrebuild/src/lib.rt) require the supplied working manifest, requests and stage rows to agree in order and length. Each request must carry the exact path and a single NUL. M199 checks the complete stage row against that path and supplied ID. M173’s relative path predicate requires exactly the prefix `blob/trees/` and identical file contents in the build manifest.

The [initial control](initial.log) also failed on predicate visibility and a missing byte equality lemma. After those fixes, removing the delimiter comparison left only the intended [open goal](negative.log).

The proof concerns supplied lists. The host splits and frames names, enumerates and copies files, and trusts stable private paths, complete coverage, the filesystem, zlib, SHA-1, the compiler and build tools. The checkout step verifies loose blobs separately. The manifest theorem does not compute their hashes. This run uses a regular-file SHA-1 snapshot and existing Rattle infrastructure. It rebuilds the tree codec only.

## Observed results

From 2,349 entries the pipeline selected 14 files totaling 46,235 bytes. Git agreed on the names and contents. The checker refused a changed source byte, missing file, altered prefix, wrong delimiter, reordered or incomplete rows and requests. All 16 pipeline executables matched their verdicts. Nine upstream scripts reported 101 passes and six skips for filesystem behavior or large files.

Both freshly built executables matched their verdicts. The reader and writer reproduced all four package trees byte for byte. Both recovered suites passed, including 132 ordered pairs, 1,728 triples, 55 Git tree round trips and 90 rejections with empty output. The primary, review and detached indexes and the working package stayed unchanged. The build log records 439 SHA-256 hashes.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport multiadd mixedadd multirestore mixedrestore trackedupdate restoredeleted restoreall dirrestore pastrestore rootrestore statrestore statadd currentbranch linkedbranch linkedstage linkedadd linkedhead linkedtree linkedpath statfile linkedrestore linkedancestor linkedhistory linkedpast linkedcached linkedread linkedshow linkedpopulate linkedfiles dirbuild linkedrebuild |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedrebuild/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedrebuild/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t2005-checkout-index-symlinks.sh t2006-checkout-index-basic.sh t2070-*sh t1010-*sh t1007-*sh t3002-ls-files-dashpath.sh t3004-ls-files-basic.sh t3012-ls-files-dedup.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
