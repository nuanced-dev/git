# M205 · Check a tracked file in a linked worktree

[Watch the walkthrough](demo.mp4) · [Build and comparisons](checked.log) · [Test](../../linkedstatus/test.py)

The [adapter](../../linkedstatus/cli.py) runs `--literal-pathspecs status --porcelain=v1 -z --untracked-files=no -- blob/trees/src/lib.rt`. It obtains the linked root through M203 and the linked stage-zero listing through M198. The [kernel](../../linkedstatus/src/lib.rt) requires the M204 traversal request and M199 index row to name the same supplied path. The [contract](../../linkedstatus/specs/Lib.antt) also binds the supplied root line and staged ID. M168 renders the two status columns using the resolved HEAD ID, index ID, staged bytes and working observation.

The host supplies a stable private sibling layout, filesystem observations, path selection, traversal, SHA-1, zlib, packet framing and process wiring. It rechecks the root, stage listing and working observation before printing. These checks assume no concurrent changes. The profile covers one literal non-executable regular file tracked at both HEAD and stage zero, or its working deletion. It assumes loose refs and objects, no filters, a supported v2 index and at most 99,999 bytes per file. Untracked files, staged additions and removals, conflicts and packed storage are outside scope. Git creates disposable history from public experiments subtrees and supplies the oracle with optional locks disabled. The candidate runs without Git on PATH.

Seven status reads matched Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2`, including the NUL terminator on changed rows. Both tracked copies started clean. Editing and staging the decoder moved the M from the working column to the index column. Restoring the original working bytes produced MM because the staged edit still differed from both copies. Removing the working file produced MD. The sibling decoder stayed clean and each status read preserved both indexes byte for byte.

All nine executables matched their full verdicts. The log records 200 hashes. Tests rejected a symlink, a damaged index checksum and mismatched staged ID, root or row path. The [negative control](negative.log) left the theorem open after removing the staged row check. The [upstream Git tests](upstream.log) recorded 133 passes and 10 skips against pinned Git.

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
COPYFILE_DISABLE=1 tar cf - loosepath directref headref currentbranch linkedbranch linkedstage linkedhead frames unframe looseread commits commitlink readhead linkedtree trees listtree oidcodec treepath largeblob linkedpath linkedshow bigstage indexheader indexentry indexrecords showfile bigstatus pathstatus bigwork stagediff addfile largewrite linkedstatus |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedstatus/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedstatus/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
for f in t2407-worktree-heads.sh t7508-status.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" || exit 1
done
```
