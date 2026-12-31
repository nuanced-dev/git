# Recover a package after checked batch staging

Build two commits in a fresh candidate repository. Use M60 for both
batches, including a mixed deletion, edit and addition. Compare the
complete reachable object graph with a separate Git repository at each
tip. Recover the final files via HEAD even after unstaged edits.

Require an ordered nonempty supported manifest equal to the recovered
path and byte pairs. Also require the entire recursive file listing to
equal those paths with a NUL after each. Challenge extra files and
truncated listings. Rebuild the recovered package under a fresh target,
compare the executable to its verdict and repeat the challenges.

## Proof and trust boundary

The [kernel](../../selfstage/src/lib.rt) combines M46 ordered manifest
equality with an exact recursive listing check. The [first proof](split.log)
left a split unresolved. After an [import ordering error](imports.log),
[head and suffix helpers](head.log) and [explicit prefix equations](prefix.log)
still left reconstruction open. Adding the take-append-drop identity closed
the [proof](build.log). The [negative control](negative.log) removed the
listing check and failed the theorem.

This covers the supplied file paths and contents. It excludes empty
directories, filesystem observation, packet adapters, orchestration,
hashing, compression, locking, compiler and checker correctness.
The recovered package uses existing dependencies and build tooling.
The candidate commands run with an empty executable search path.
The harness invokes Git separately to build the oracle and inspect both
repositories. The [upstream baseline](upstream.log) on Git
dec13ab65fd1479d0d70a320aeac692fd289dcf2 passed 75 tests with six skips.

## Results

The [rehearsal](../../selfstage/test.py) matched Git's 11 reachable objects
at the root and 20 at the child, including each object's type and bytes.
Strict fsck passed. The second batch removed a temporary file, edited the
kernel and added four files. The recursive listing matched Git exactly.
All eight committed files survived recovery despite an unstaged kernel edit.

The [receipt](checked.log) records 277 source inputs. All 29 initial
executables matched their full verdicts. A fresh target built from the
recovered files passed its own verdict comparison too. Both builds accepted
two valid manifests and rejected 16 challenges each. The [binary comparison](sections.log)
found identical machine code in the .text sections. The full binaries
differ in build ID and embedded source path. See the [24-second demo](demo.mp4).

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexencode indexsequence indexpaths indexwrite indexfile indexinstall indexsnapshot indexupdate frames unframe loosepath looseread loosewrite addfile treegroup trees treewrite nestedtree commits commitwrite makecommit commitlink treelink selfsnapshot directref refupdate headref headfile advance initrepo listtree treefiles indexremove stagepath stagebatch oidcodec indexlookup batchcheck checkedbatch blobguard rebuild selfstage |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/selfstage/check.sh negative
docker exec "$box" bash /rt/rattle/selfstage/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexencode|indexsequence|indexpaths|indexwrite|indexfile|indexinstall|indexsnapshot|indexupdate|frames|unframe|loosepath|looseread|loosewrite|addfile|treegroup|trees|treewrite|nestedtree|commits|commitwrite|makecommit|commitlink|treelink|selfsnapshot|directref|refupdate|headref|headfile|advance|initrepo|listtree|treefiles|indexremove|stagepath|stagebatch|oidcodec|indexlookup|batchcheck|checkedbatch|blobguard|rebuild|selfstage)/' evidence/selfstage/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t3700-add.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1100-commit-tree-options.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t7007-show.sh` in the test directory.
The [check script](../../selfstage/check.sh) copies the checked executables and runs the temporary repository test.
Use only disposable repositories. This writes objects and stages files.

For the section comparison use the fresh label printed by the run in
place of recovered_y8473is8. Run inside the container before cleaning Bazel.

```bash
cd /rt/rattle
d=$(mktemp -d)
for p in selfstage recovered_y8473is8; do
    f=bazel-bin/$p/candidate
    cmp "$f" "$f.verdict"
    objcopy -O binary --only-section=.text "$f" "$d/$p"
    sha256sum "$f" "$d/$p"
    readelf -n "$f" | grep 'Build ID'
    od -Ax -tc -j8192 -N40 "$f"
done
cmp "$d/selfstage" "$d/recovered_y8473is8"
cmp -l bazel-bin/{selfstage,recovered_y8473is8}/candidate | awk '{print $1}'
```
