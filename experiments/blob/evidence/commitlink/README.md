# Milestone 15 · following one commit link

From a full lowercase SHA-1 ID naming a loose commit, resolve one
selector. `^{tree}` selects its tree. `^1` and `^2` select its first
and second parents in stored order. Return the full target ID and LF
only after checking the target exists, hashes to the selected ID and
has the expected type. Missing parents are errors.

The [specification](../../commitlink/specs/Lib.antt) defines selection
on [bounded canonical commits](../commit-codec/README.md). Given a
source type, a selector and the body, prove success exactly for an
available link, its exact ID bytes and the expected target type.
Object lookup is separate from field selection.

## Review and evidence

The [total function](../../commitlink/src/lib.rt) requires 9,999 bytes of
scratch. It checks the type and bounds, decodes the full body, then selects
a field. The specification uses the independent field model and exact
re-encoding. A line beginning with `parent` in the message cannot supply
another link. The [negative control](negative.log) returned parent one
for parent two and failed the target equality proof.

* [Full build](build.log) and [restored run](checked.log) cover the theorem,
  36 matching package input hashes and both tested binaries compared byte
  for byte with their verdicts. [Watch the 24-second recap](demo.mp4).
* [Differential tests](../../commitlink/test.py) used compiled Git
  `dec13ab65fd1479d0d70a320aeac692fd289dcf2` in a temporary SHA-1 repository.
  All 11 IDs matched both the input graph and `rev-parse --verify` across
  a root, two children and two merges with opposite parent order. Four
  absent parents produced empty output with Git exit 128 and resolver exit 2.
  Two steps reached the root. A 9,999-byte commit succeeded.
* The resolver rejected 13 unsupported inputs, eight missing, mistyped
  or substituted targets and four direct protocol or source errors.
  These are profile checks. Git supports other selectors and headers.
  [Upstream t6101](upstream.log) passed all 38 checks on Git itself.

The [host](../../commitlink/resolve.py) uses the [loose reader](../looseread/README.md)
for both endpoints. It checks target framing and type only. Target body
grammar, graph integrity and snapshot consistency are outside this theorem.
We trust the model, Rattle and compiler, CLI packet handling, Python,
filesystem, decompression and SHA-1 computation. No refs, packs, tags,
replacement objects, shallow history or general revision syntax are handled.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar. For the upstream suite use the
[separate test helper build](../commit-codec/README.md#replay).

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - frames unframe loosepath looseread commits commitlink |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/commitlink/check.sh negative
docker exec "$box" bash /rt/rattle/commitlink/check.sh
grep -E '^[0-9a-f]{64}  (blob|frames|unframe|loosepath|looseread|commits|commitlink)/' evidence/commitlink/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Run `GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh` in the
compiled Git test directory. For manual use reproduce the layout of
[check.sh](../../commitlink/check.sh) with both copied candidates. From
their common parent run
`python3 commitlink/resolve.py OBJECT_DIRECTORY FULL_ID '^{tree}'`.
Use `^1` or `^2` for parents. Lookup failures return 2 with empty stdout.
