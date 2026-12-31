# M89 · Compare HEAD with a first-parent ancestor

In the merge fixture, comparing HEAD with its first parent shows four changes. Its second parent has the same tree as HEAD. Substituting that parent would hide all four changes. The [checker](../../historydiff/src/lib.rt) rejects the substitution even with a valid commit pair and matching empty report.

## Scope and trust

The total function succeeds exactly for the [specified relation](../../historydiff/specs/Lib.antt) on typed inputs with sufficient space. M64 checks a prefix of exactly N + 1 commit ID and body pairs starting at the supplied tip, following first parents. The older endpoint must encode to the selected ID line. M88 verifies both endpoint frames, their trees and the proposed report. The proof gives the successful output length and bytes, including raw paths and NUL delimiters.

The [driver](../../historydiff/diff.py) accepts canonical HEAD~N for 0 through 31 in a stable, standalone loose SHA-1 repository. It uses separate checked programs for HEAD, object reads and parent selection. It trusts their orchestration, especially the association of each intermediate body with its ID. The theorem starts with a supplied tip and prefix. Hashing, inflation, framing, filesystem access, specifications and toolchain remain trusted. No replacement refs, grafts, shallow boundaries, packed storage or rename detection. [M88 limits](../commitdiff/README.md) apply, including 128 regular files per side and two tree levels. Selection adds a 9,999-byte buffer and two 41-byte arrays.

## Evidence

The [first build](initial.log) needed a byte equality proof. Adding that lemma [passed verification](build.log). Removing the selected ID check [failed the theorem](negative.log). All five tested executables matched their verdicts in the [final run](checked.log). All 161 package hashes matched locally and 152 dependencies matched the public parent.

The [disposable fixture](../../historydiff/test.py) matched output and success status for six distinct comparisons with Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` using `git diff --no-renames --name-status -z HEAD~N HEAD --`. It covered attached and detached HEAD, nested raw names, a merge, equal trees and the root. The checker rejected three endpoint substitutions and three packet faults. The driver refused five invalid or unsupported requests and a corrupt subtree without emitting partial output. All 102 [upstream tests](upstream.log) passed on Git.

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
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck twolevel indexentry indexheader indexrecords stagediff revisiondiff treediff diffcheck leveldiff commits commitlink readhead commitdiff ancestor directref headref historydiff |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/historydiff/check.sh negative
docker exec "$box" bash /rt/rattle/historydiff/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck|twolevel|indexentry|indexheader|indexrecords|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commits|commitlink|readhead|commitdiff|ancestor|directref|headref|historydiff)/' evidence/historydiff/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh` in the test directory.
The [check script](../../historydiff/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
