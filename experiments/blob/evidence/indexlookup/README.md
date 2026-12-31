# Reading a staged file by literal path

For any sequence of staged ID and path pairs, failure means exactly that all
paths differ from the query. On success the ID belongs to the first exact
byte match. The driver requires a validated, strictly sorted M35 snapshot
with unique paths, checks the path profile and converts the ID with M21.
M11 must recover a loose blob. The worktree and HEAD never supply file bytes.

Compare both the selected ID and raw bytes against compiled Git in temporary
repositories, including a staged edit followed by an unstaged edit. Challenge
absence, type, checksum, stage syntax and exact equality independently.

## Results and trust

The [proof](../../indexlookup/src/lib.rt) covers a total search on typed
entries. [Rattle built it](build.log) at O3 with fallback disabled.
The [negative control](negative.log) substitutes
the matching name for its ID and fails the exact-result obligation.
The [restored run](checked.log) matched all three tested executables to their
verdicts and 84 package inputs to the checkout. See the [24-second replay](demo.mp4).

The [comparison](../../indexlookup/test.py) used Git
`dec13ab65fd1479d0d70a320aeac692fd289dcf2`. All nine initial IDs and bodies
matched `ls-files --stage -z` and `show :path --`, including an empty file and
non-UTF-8 nested name. After restaging 9,999 bytes, editing and then deleting
the file left both staged reads identical to Git. Four absent queries failed
on both sides. The candidate also rejected seven out-of-profile queries and
five invalid or unsupported states. Git itself passed [18 t7007 tests](upstream.log).

Run `python3 indexlookup/lookup.py --git-dir DIR show :path --` with the
sibling executable layout below. Paths are root-relative, literal and bounded
to 16 components and 4,094 bytes. Explicit digit stages including zero are
excluded. Git supports a wider language and storage formats. This subset
requires an existing SHA-1 v2 index with up to 128 stage-zero 100644 entries
and a loose blob of at most 9,999 bytes. Errors emit no file data.

Trust includes Rattle and its toolchain, the specifications, CLI framing,
Python composition, a stable private repository, filesystem reads, zlib and
hashlib. The search proof starts at the typed entries. The differential tests
exercise the connections between separately checked packages.

## Replay

From `experiments/blob`, prepare a disposable Linux container with
[setup.sh](../../setup.sh) and [reference.sh](../../reference.sh).
On macOS add `--no-xattrs` to tar.

```bash
set -eo pipefail
box=${BOX:-vgblob}
COPYFILE_DISABLE=1 tar cf - BUILD.bazel src specs proofs main.rs |
  docker exec -i -w /rt/rattle/blob "$box" tar xf -
COPYFILE_DISABLE=1 tar cf - showfile indexentry indexheader indexrecords indexfile indexsnapshot frames unframe loosepath looseread indexencode indexsequence indexpaths oidcodec indexlookup |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/indexlookup/check.sh negative
docker exec "$box" bash /rt/rattle/indexlookup/check.sh
grep -E '^[0-9a-f]{64}  (blob|showfile|indexentry|indexheader|indexrecords|indexfile|indexsnapshot|frames|unframe|loosepath|looseread|indexencode|indexsequence|indexpaths|oidcodec|indexlookup)/' evidence/indexlookup/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t7007-show.sh` in the test directory.
The [check script](../../indexlookup/check.sh) assembles sibling
packages, copies the tested binaries and runs the temporary repository test.
Use only disposable repositories. This writes objects and stages files.
