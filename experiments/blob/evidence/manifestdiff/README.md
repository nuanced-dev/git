# M93 · Check reported modifications against file bytes

A two-file report can hide an edit to a third file. In the [fixture](../../manifestdiff/test.py), the third file changes from hex `00 41` to `00 42`. The checker rejects the two-file report even though the first two changes match it exactly.

## Scope and trust

The [total function](../../manifestdiff/src/lib.rt) accepts exactly the [specified relation](../../manifestdiff/specs/Lib.antt). Both supplied manifests must contain the same nonempty sequence of strictly ordered paths. For each pair of equal file bodies, the report consumes no bytes. For different bodies it consumes M, NUL, the exact path bytes and NUL. Both lists and the report must finish together.

This models modifications of regular files with unchanged modes. It handles 1–128 entries, bodies up to 9,999 bytes and literal paths up to 4,094 bytes in at most 16 components. It excludes additions, deletions, renames and mode changes. It checks paths individually and assumes the manifests come from realizable snapshots. It does not resolve commits or authenticate the supplied manifests. Packet parsing, I/O, specifications and the toolchain remain trusted. The checker compares bytes directly without hashing.

## Evidence

The [build](build.log) passed. Treating every pair as unchanged [broke the theorem](negative.log). The [final run](checked.log) rebuilt the executable with a 4,200,000-byte input ceiling and matched it to its verdict. All 36 package input hashes matched locally and 28 dependencies matched the public parent.

Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` produced eight name-status reports for all subsets of three edits. The executable accepted the eight correct pairings and rejected all 56 mismatches. The test included binary contents and a path with tab, newline and a non-UTF-8 byte. Seven malformed reports and ten unsupported or misaligned pairs failed. A 4,133,250-byte packet with 128 changed files at the path and body limits passed. All 64 [upstream tests](upstream.log) passed on Git.

[Watch the 24-second recap](demo.mp4).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry frames addfile rebuild manifestdiff |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/manifestdiff/check.sh negative
docker exec "$box" bash /rt/rattle/manifestdiff/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|frames|addfile|rebuild|manifestdiff)/' evidence/manifestdiff/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh` in the test directory.
The [check script](../../manifestdiff/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
