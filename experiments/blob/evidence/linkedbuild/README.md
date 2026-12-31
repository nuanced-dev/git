# M201 · Rebuild the tree reader and writer from a linked export

[Watch the walkthrough](demo.mp4) or inspect the [verification log](checked.log) and [test](../../linkedbuild/test.py).

Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 creates disposable linked worktrees at adjacent public experiments snapshots. The review index holds an extra comment in the decoder. A second edit stays on disk. The [M200 export](../linkedcheckout/README.md) supplies the 14 files copied into one fresh build package. Git independently exports the same names and reads each staged blob for comparison.

## Proof and trust

The [kernel](../../linkedbuild/src/lib.rt) checks the [manifest contract](../../linkedbuild/specs/Lib.antt). Each supplied stage-zero row must match the corresponding source path and supplied ID in order. The [M173 check](../dirbuild/README.md) requires the same bodies under the exported paths and the package-relative build paths. The checker rejects extra or missing entries.

The [initial verification](first.log) lacked a termination measure. That also affected the [initial negative run](first-negative.log). The [measure](../../linkedbuild/proofs/Invariants.antt) decreases with the remaining source count. With it, the [negative control](negative.log) fails only on the omitted staged-row check.

The test trusts Git for snapshot preparation, staging, manifest enumeration, the ID-to-body association and reference results. Host file I/O, hashing, compression, packet framing, copying, the compiler and verification tools remain trusted. The proof compares supplied lists. It cannot detect an entry omitted from every list. The M200 linked layout, regular files, loose SHA-1 objects and bounded v2 index restrictions apply. Only this known source package is built and executed.

## Observed results

The export matched Git across 14 files and 46,256 bytes. The build used the 11,289-byte staged decoder. The 11,305-byte working copy and all three indexes stayed unchanged. The checker rejected reordered or missing rows, a crossed package prefix, a one-byte source change, a missing build file and an incomplete export.

The six supporting executables and both freshly built tools matched their respective verdicts byte for byte. All 130 source hash checks passed. The rebuilt reader matched Git on all four trees in the staged package rooted at `9d06a007453b08edbd3cb192919fd7cea4b5f7ef`. The writer reproduced every tree body exactly.

Both recovered suites passed, including 132 ordered pairs, 1,728 triples, 55 Git tree round trips and 90 rejected inputs with empty stdout. The separate [upstream Git tests](upstream.log) passed 86 cases and skipped six.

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
COPYFILE_DISABLE=1 tar cf - loosepath directref headref currentbranch linkedbranch showfile oidcodec indexheader indexentry indexrecords bigstage linkedstage largeblob treepath frames unframe looseread linkedshow addfile largecheckout dircheckout linkedcheckout rebuild largeexport dirbuild linkedbuild |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedbuild/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedbuild/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t2005-*sh t2006-*sh t2070-*sh t1010-*sh t1007-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
