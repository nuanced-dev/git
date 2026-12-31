# Porcelain v1 for one tracked path

Report the staged code X and worktree code Y as two ASCII bytes followed
by a space, the literal path and NUL. Suppress a clean pair. X may be
space, A, D or M. Y may be space, D or M. A staged deletion requires a
blank Y because untracked files are hidden, even after recreation.

Prove the byte format and acceptance conditions. Compare all ten allowed
pairs with Git in a private repository. Challenge invalid pairs, malformed
paths, raw names and broken objects. Check the index stays unchanged.

## Scope and trust

From a repository root run
`python3 /path/to/pathstatus/status.py --literal-pathspecs status --porcelain=v1 -z -uno --no-renames -- PATH`
with the sibling executable layout below. Use one tracked root-relative
regular path, a stable private SHA-1 repository, an existing supported HEAD
commit and an existing stage-zero v2 index. The [staged](../stagediff/README.md)
and [worktree](../workdiff/README.md) restrictions apply, including 9,999-byte
blobs, loose objects, no transformations and no mode changes. The driver
rejects a path absent from both HEAD and the index even if Git prints nothing.
There is no discovery of untracked files, renames, conflicts or directories.

[The renderer](../../pathstatus/src/lib.rt) proves acceptance for exactly
the specified pairs and M17 paths of up to 4,094 bytes. With a buffer of
path length plus four it proves the emit decision and every emitted byte.
The [driver](../../pathstatus/status.py) trusts the repository to stay
unchanged across both reads. Trust also includes the specifications, Rattle
toolchain, CLI framing and output, Python composition, filesystem, zlib and
hashlib. The end-to-end test checks the handoff between the two comparisons
and the renderer.

The [first build](import.log) lacked the list constructor import. Adding
that import allowed the [optimized build](build.log) to pass. The
[negative control](negative.log) swapped X and Y and failed the row proof.

## Results

The [restored check](checked.log) matched all ten tested executables to
their verdicts and all 141 package inputs to the checkout. The 132
dependency inputs matched the public parent. The [test](../../pathstatus/test.py)
gave Git a separate identical index and verified the original remained
unchanged. All 11 comparisons against Git
`dec13ab65fd1479d0d70a320aeac692fd289dcf2` matched output bytes and exit
status, covering every pair and repeating staged deletion after recreation.
Four unsupported reads and nine invalid packets failed without output.

[Upstream t7508](upstream.log) ran on Git with 121 passes and ten skips
for terminal, permissions and expensive-test prerequisites.
The [24-second demo](demo.mp4) shows how the columns interact.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexfile indexsnapshot frames unframe loosepath looseread indexencode indexsequence indexpaths oidcodec indexlookup trees commits commitlink listtree directref headref stagediff workdiff pathstatus |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/pathstatus/check.sh negative
docker exec "$box" bash /rt/rattle/pathstatus/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexfile|indexsnapshot|frames|unframe|loosepath|looseread|indexencode|indexsequence|indexpaths|oidcodec|indexlookup|trees|commits|commitlink|listtree|directref|headref|stagediff|workdiff|pathstatus)/' evidence/pathstatus/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t7508-status.sh` in the test directory.
The [check script](../../pathstatus/check.sh) assembles sibling
packages, copies the tested binaries and runs the temporary repository test.
Use only disposable repositories. This writes objects and stages files.
