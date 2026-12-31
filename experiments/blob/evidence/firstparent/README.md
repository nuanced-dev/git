# Walk first parents from HEAD

Check a supplied sequence of one to 32 loose commit IDs and bodies.
Require the first ID to equal HEAD, each next ID to equal the previous
commit’s first parent and the final commit to have no parents.
Validate every ID and body. On success emit each lowercase ID followed
by LF in traversal order. Refuse invalid or incomplete chains without
partial stdout. The host associates each body with its ID through M11.

Compare Git rev-list --first-parent HEAD on private SHA-1 histories.
Challenge second-parent substitutions, omitted or extra commits, broken
objects, detached HEAD and the depth limit. Exclude shallow repositories,
grafts, replacements, packed objects and unsupported commit headers.

## Proof and boundary

The [Rattle function](../../firstparent/src/lib.rt) checks the supplied
sequence against the [chain specification](../../firstparent/specs/Lib.antt).
With 9,999 bytes of scratch and 41 output bytes per supplied row, success
is equivalent to acceptance and yields exactly the ordered ID lines.
The [build](build.log) passed. An initial sed delimiter error stopped the
mutation script before checking. After correcting it, the [control](negative.log)
failed the theorem when the walk used the second parent.

The [first root test](root.log) caught a host error. The M15 executable
reports an unavailable parent with exit 2. The [driver](../../firstparent/history.py)
now treats this as a possible end and still requires M63 to decode the
entire sequence and confirm the root. It buffers output until success.

M19 resolves HEAD and M11 reads loose objects. The graph is assumed
stable. Trust includes the ID-to-body association, packet adapters,
filesystem, hashing, compression, compiler and proof tooling. The proof
does not validate unvisited parents, trees or general repository integrity.

## Results

The [receipt](checked.log) records 65 source inputs and five executable
copies identical to their verdicts. The [test](../../firstparent/test.py)
matched Git dec13ab65fd1479d0d70a320aeac692fd289dcf2 on five histories,
including reversed merge parents and a detached tip at 32 commits.
Git also listed 33 commits, which exceeds this profile. Ten malformed
walk packets produced no partial output. Missing, damaged and wrong-type
parents, malformed bodies and unsupported headers failed closed.
Git passed all 24 [upstream tests](upstream.log).
Watch the [24-second demo](demo.mp4).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile rebuild frames unframe loosepath looseread commits commitlink directref headref firstparent |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/firstparent/check.sh negative
docker exec "$box" bash /rt/rattle/firstparent/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|rebuild|frames|unframe|loosepath|looseread|commits|commitlink|directref|headref|firstparent)/' evidence/firstparent/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t6000-rev-list-misc.sh` in the test directory.
The [check script](../../firstparent/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This writes objects and changes private test refs.
