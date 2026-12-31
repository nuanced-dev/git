# M270 · List untracked files before staging and after restoring a draft

[Reviewed walkthrough](demo.mp4) · [Capture identity](identity.txt) · [Comparison](checked.log) · [Test](../../linkedothers/test.py)

The [adapter](../../linkedothers/cli.py) implements `git --literal-pathspecs ls-files --others -z -- blob/trees/` for a bounded directory in a disposable linked worktree. Git prepares two public experiments snapshots. Candidate commands run with Git off PATH. The walkthrough shows log excerpts.

All four listings matched Git at `dec13ab65fd1479d0d70a320aeac692fd289dcf2` byte for byte. The new file appeared before staging, disappeared after M268 staged it and returned when M269 unstaged the addition. The later binary draft survived. The final listing included three paths in byte order, including a space and nested names. An outside file stayed out of the results. A symlink caused refusal. Listing preserved both linked indexes.

## Proof boundary

For each observed name, the [kernel](../../linkedothers/src/lib.rt) checks membership in the literal directory and absence from every supplied tracked name. With a buffer of path length plus one, the [contract](../../linkedothers/specs/Lib.antt) gives the exact NUL-terminated row on selection and unchanged storage otherwise. Omitting the tracked-name check failed the [return proof](negative.log). All 24 executables matched their verdicts. The run recorded 486 hashes including 403 inputs matched against the prior public tree.

M218 supplies the directory’s stage names. The host enumerates and sorts observations, supplies complete inputs, rechecks both name sets and concatenates results. Packet parsing and filesystem access remain trusted. This assumes stable private siblings, a stage-zero v2 index, regular files, no nested repositories, up to 128 tracked and 128 observed names, at most 256 scanned entries and paths up to 4,094 bytes. No exclude rules are requested.

## Upstream checks

The [initial run](upstream.log) and [fresh-root run](retest.log) both failed t3000 case 4. Rosetta created an empty .cache/rosetta under the test HOME, adding [one unexpected directory](cache.log) to the separate --directory case. The test harness unsets XDG_CACHE_HOME. The six scripts in the fresh-root run recorded 101 passes, six skips and one failure. With HOME outside the fixture in a disposable harness copy, [all 15 t3000 tests](isolated.log) passed with unchanged assertions. This gives 102 passes and six skips when substituting that suite.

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
COPYFILE_DISABLE=1 tar cf - loosepath addfile ancestor ancestorpath bigadd bigcached bigindex biginsert bigremove bigreplace bigstage bigstatus bigwork branchtip chaincheck commitlink commits currentbranch diffcheck directref dirfiles dirrestore dirstatus frames headref indexencode indexentry indexheader indexpaths indexrecords indexsequence largeadd largeblob largewrite linkedadd linkedaddedstatus linkedbranch linkeddeletedstatus linkeddirstatus linkedfiles linkedhead linkedinsert linkedunstage linkedothers linkedmultistatus linkedpath linkedshow linkedstage linkedstatus linkedtree listtree looseread loosewrite mixedadd mixedrestore multiadd multirestore oidcodec pastrestore pathstatus readhead rebuild recursivediff recursivetree restoreall restoredeleted revisiondiff rootrestore showfile stagediff statadd statfile statrestore trackedupdate treediff treepath trees unframe |
  docker exec -i -w /rt/rattle "$BOX" tar xf -
docker exec "$BOX" bash /rt/rattle/linkedothers/check.sh negative
docker exec -i "$BOX" bash /rt/rattle/linkedothers/check.sh <"$pack"
```

For upstream tests use the [test helper build](../commit-codec/README.md#replay) and run in Git’s test directory.

```bash
root=$(mktemp -d)
for f in t2407-worktree-heads.sh t3004-ls-files-basic.sh t3009-ls-files-others-nonsubmodule.sh t2070-restore.sh t3700-add.sh; do
  GIT_TEST_DEFAULT_HASH=sha1 sh "$f" --root="$root" --verbose-log || exit 1
done
```

For the Rosetta-specific rerun from the same test directory, use a separate HOME in a temporary copy of the harness.

```bash
r=$(mktemp -d)
mkdir "$r/home" "$r/isolated"
sed 's|^HOME="$TRASH_DIRECTORY"|HOME="'"$r"'/home"|' test-lib.sh >"$r/lib.sh"
sed "s|^\. ./test-lib.sh|. $r/lib.sh|" t3000-ls-files-others.sh >"$r/t3000-ls-files-others.sh"
GIT_TEST_DEFAULT_HASH=sha1 sh "$r/t3000-ls-files-others.sh" --root="$r/isolated" --verbose-log
```
