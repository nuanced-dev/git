# M72 · Rebuild from a committed tree

Accept exactly when the expected package is valid, its NUL-delimited names equal the supplied recursive HEAD listing and its files match the complete supplied export under `out/` in order and byte for byte.

Create two commits in disposable repositories, discard both test indexes and reconstruct them from HEAD. Compare all reachable objects, index rows and exports with independent Git. Keep a broken local edit and an untracked file out of the build. Check a fresh Bazel target built from the export against its own verdict and repeat the manifest challenges.

## Scope and trust

[The specification](../../headbuild/specs/Lib.antt) requires a nonempty ordered manifest of up to 128 files, each at most 9,999 bytes, with supported literal paths. The [checker](../../headbuild/src/lib.rt) combines M61 listing equality with M69 export equality. An extra name, missing row, changed prefix or different file body violates the contract. The [build](build.log) succeeded and the [negative control](negative.log) failed its theorem when export checking was removed.

The proof starts at the supplied manifests and listing. The [rehearsal](../../headbuild/test.py) tests the host composition. It trusts Python for orchestration, filesystem enumeration, copying, compression and digest computation, Rust for input framing, and the Rattle toolchain and specifications. Candidate commands run with an empty command search path. Git provides the separate reference repository and inspects both histories.

Only the checker package is recovered. Its dependencies, compiler and build infrastructure remain in the existing workspace. The new label forces a separate target. Use disposable private SHA-1 repositories with loose objects, stable refs, no hooks, filters or reflogs and supported stage-zero files.

## Evidence

The reference is Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`. The [four upstream suites](upstream.log) passed 18 tests and skipped two filesystem-specific cases.

In the [checked run](checked.log), all 33 executables matched their verdicts. Of the 316 package input hashes checked locally, 308 also matched the published parent. Git agreed on all 11 objects reachable from the root and all 20 reachable from the child. Strict fsck passed. The reconstructed stage listings and exports matched, including all eight committed package files. The broken edit and untracked file stayed out.

The recovered executable matched its own verdict. Both builds accepted two valid cases and rejected all 19 challenges each. Their machine code in `.text` matched exactly. The [binary comparison](binary.log) shows differences in the build ID and embedded source path.

[Watch the 24-second test recap](demo.mp4).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage readtree readhead checkoutfile checkoutall stagebuild headbuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/headbuild/check.sh negative
docker exec "$box" bash /rt/rattle/headbuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage|readtree|readhead|checkoutfile|checkoutall|stagebuild|headbuild)/' evidence/headbuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t1009-read-tree-new-index.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1012-read-tree-df.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh` in the test directory.
The [check script](../../headbuild/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This creates private test repositories and installs temporary indexes.
