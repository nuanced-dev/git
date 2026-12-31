# Check the staging request before writing the index

Require the original ordered paths to equal the edit paths exactly.
Require the M58 relation between the original staged entries, observations
and proposed entries. Reject missing, extra, substituted and reordered
observations even if the resulting proposal agrees with them.

Keep the original snapshot, requested paths and observed effects separate
from the evolving proposal. Check the final packet before calling M34 with
the same immutable packet and expected index. Test Git staging and inject
faults before publication. A failed check must never reach installation.

## Evidence and trust

The [kernel](../../checkedbatch/src/lib.rt) proves acceptance exactly when
the original paths match the observed edit paths in order and the M58
transition holds. The [build](build.log) passed. The [negative control](negative.log)
removed the original path comparison and failed the theorem.

The [checked run](checked.log) records 143 source inputs and matches ten
tested executable copies to their verdicts. The [test](../../checkedbatch/test.py)
compared four staged listings and tree IDs with Git
dec13ab65fd1479d0d70a320aeac692fd289dcf2, including the validator source
and specification, raw names and a 16-path batch. A late missing untracked
path matched exit 128 and empty stdout. Git passed 58 [upstream tests](upstream.log)
with six prerequisite skips. See the [24-second demo](demo.mp4).

All eight injected faults stopped at the checker with zero calls to install
and unchanged index bytes. Four changed the observation list by dropping,
adding, substituting or reordering edits. Four corrupted the proposed index
by changing an ID, adding or losing a sibling, or undoing a deletion.
A competing Git update survived the separate stale-snapshot check.

The [driver](../../checkedbatch/batch.py) reprojects the original index
and checks the proposal before passing it to M34. The proof trusts the
supplied observations. It cannot catch a consistently wrong observed ID
and proposal for the correct path. Python, Rust packet adapters, worktree
reads, hashing, compression, locking, rename and the verification toolchain
remain trusted. The [M57 limits](../stagebatch/README.md) apply, including
possible leftover loose objects after refusal.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/checkedbatch/check.sh negative
docker exec "$box" bash /rt/rattle/checkedbatch/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch)/' evidence/checkedbatch/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3700-add.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3703-add-magic-pathspec.sh` in the test directory.
The [check script](../../checkedbatch/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This writes objects and stages files.
