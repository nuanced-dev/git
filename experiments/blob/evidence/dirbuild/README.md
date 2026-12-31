# M173 · Rebuild the decoder from the staged directory

The [rehearsal](../../dirbuild/test.py) starts with the public experiments snapshot in a disposable repository. Git Verified reads the full index from HEAD, stages a comment in `blob/trees/src/lib.rt`, then leaves a second comment unstaged. It lists the decoder directory with [M171](../dirfiles/README.md) and feeds the NUL-delimited result to [M172](../dircheckout/README.md). Pinned Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 supplies independent staged bytes and a reference checkout. The build uses the candidate export.

## Proof and trust

The [specification](../../dirbuild/specs/Lib.antt) relates three ordered manifests. [M152](../largeexport/README.md) requires the exported files to match the staged inputs under `out/`. The [kernel](../../dirbuild/src/lib.rt) also requires every staged path to equal `blob/trees/` followed by its package-relative build path, with identical contents, order and count. The [termination measure](../../dirbuild/proofs/Invariants.antt) decreases with each staged entry. Bounds are 128 files and 99,999 bytes per body. The [driver](../../dirbuild/main.rs) limits the packet to 41 MB.

The host supplies the manifests and remains trusted for complete enumeration, object lookup, framing, SHA-1, compression, filesystem stability, copying and process execution. The checker accepts three empty lists. The rehearsal separately requires the 14 actual files and expected package tree. The proof does not establish compiler correctness, that Bazel consumed the observed bytes, or that the external blob library, build rules and toolchain came from this export. [M140 regressions](../../fixedroles/test.py) remain separate.

## Comparison

The [initial attempt](initial.log) used a reserved identifier. After renaming it, a [negative control](negative.log) failed the return contract when the body comparison was bypassed. The [first full check](first.log) required an explicit recursion measure. The corrected [run](checked.log) includes the executable comparisons. The [upstream suites](upstream.log) recorded 74 passes and six skips. See the [edited 24-second recap](demo.mp4).

In the 2,349-entry index, the decoder grew from 11,268 bytes at HEAD to 11,283 staged bytes. The extra working edit brought it to 11,295 bytes. The export matched Git across all 14 files and 46,250 bytes. A substituted directory prefix, changed source byte, missing build file and incomplete export were each refused. The staged manifest matched the package before and after the build and in the replay directory.

All 17 initial executables and both freshly rebuilt tools matched their verdicts. The rebuilt reader decoded all four staged package trees and the writer reproduced their exact Git bodies. The root was `673001248c2248a56bb1b554656f7a1b5f3aa660`. Both recovered suites passed, including 132 ordered pairs, 1,728 triples, 55 Git tree round trips and 90 rejected inputs with empty stdout.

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
  indexfile indexinstall indexsnapshot indexupdate addfile largeadd treegroup treewrite nestedtree largelevel commits directref makecommit commitwrite stagedcommit headref refupdate selfsnapshot advance stagedbranch branchtip readhead commitlink rebuild ancestor chaincheck ancestorpath ancestorfile stagebatch batchcheck indexlookup unstage restorefrom indexremove largerestore largecheckout checkoutfile checkoutall recursivetree stagediff revisiondiff treediff diffcheck bigindex bigstage recursivediff bigcached bigreplace bigadd biginsert bigtree presenttree bigcommit bigwork pathstatus bigremove bigchanges dirstatus dirfiles dircheckout largeexport dirbuild |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/dirbuild/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/dirbuild/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2005-*sh t2006-*sh t2070-*sh t1010-*sh t1007-*sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
