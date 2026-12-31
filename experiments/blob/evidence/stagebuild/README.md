# M69 · Rebuild a checker from its staged export

Require a nonempty ordered source manifest of at most 128 files within M46 bounds. Check the entire observed export in order against that manifest. Each path must be exactly `out/` followed by the corresponding literal source path and each body must match byte for byte. Reject omissions, extras, substitutions and reordering.

Initialize a private repository with M45, stage the actual package with M60 in two batches, then introduce a broken unstaged edit and an untracked file. Export with M68. Compare with independent Git staging and checkout. Only rebuild after comparing all exported files with the known package. Use a fresh Bazel label and challenge both executables. Mutate the body comparison to test the proof.

## Scope and trust

The [specification](../../stagebuild/specs/Lib.antt) applies M46’s ordered source bounds to the expected list. Comparing that list to itself establishes its shape only. The [total checker](../../stagebuild/src/lib.rt) independently checks M37 literal paths, exact M67 prefixes, unchanged contents and simultaneous exhaustion of both lists. Acceptance is proved in both directions for the supplied manifests.

The [rehearsal](../../stagebuild/test.py) runs candidate commands with an empty executable search path. The oracle uses a separate SHA-1 repository and compiled Git. Only the eight known package files are staged for the final export. A temporary file is removed in the second batch. The driver enumerates output files, rejects symlinks, checks bytes against known inputs, copies the package to a fresh label and checks each input again before building.

This exercises a single package within the existing Rattle workspace. Dependencies, Bazel, the proof system, compiler, machine tools, filesystem enumeration and copying, process transport, hashing and compression remain trusted. No claim covers arbitrary repositories, empty directories, permissions, rebuilding the toolchain or running untrusted source. M60 and M68 require private, stable case-sensitive repositories with supported regular files and no filters.

The [optimized build](build.log) disables fallback. Ignoring byte changes [failed the proof](negative.log). The script restores the original before testing. Pinned Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` passed [62 upstream checks](upstream.log) across t2005, t2006 and t3700 with eight skips.

## Results

The [checked rehearsal](checked.log) recovered all eight package files. The stage listing and exported files matched independent Git results. Neither the broken edit nor the untracked file entered the rebuild. All 192 package input hashes matched, including 184 from the public parent. The 15 initial executables and the fresh rebuild each matched their own verdicts. Both checker builds accepted two valid manifests and refused 14 challenges each.

The [binary comparison](binaries.log) found identical 130,288-byte `.text` sections. Whole-file hashes differed. Replacing the package label alone left a mismatch. Accounting for the build ID and the length-prefixed source path with its padding explained every differing byte in this run. The [reviewed 24-second demo](demo.mp4) covers staging, export, proof mutation and rebuilding.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile directref headref initrepo checkoutfile checkoutall indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild stagebuild |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/stagebuild/check.sh negative
docker exec "$box" bash /rt/rattle/stagebuild/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|directref|headref|initrepo|checkoutfile|checkoutall|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|stagebuild)/' evidence/stagebuild/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t2005-checkout-index-symlinks.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t2006-checkout-index-basic.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3700-add.sh` in the test directory.
The [check script](../../stagebuild/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This creates private test repositories and exports staged files.
