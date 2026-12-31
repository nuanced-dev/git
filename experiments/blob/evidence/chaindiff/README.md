# M91 · Check every first-parent frame before comparing files

The [merge fixture](../../chaindiff/test.py) has four changes between HEAD~2 and HEAD. Redirecting the middle commit to its other parent makes the proposed diff empty. We passed that altered prefix and an internally consistent empty report directly to the M89 kernel, which accepted them under its supplied-body contract. M91 rejected the same substitution against the actual merge frame. This challenge bypasses the normal driver.

## Scope and trust

The [total function](../../chaindiff/src/lib.rt) succeeds exactly for the [specified relation](../../chaindiff/specs/Lib.antt) on typed inputs with sufficient space. M90 checks the first-parent chain from the supplied tip and matches each body to its corresponding loose frame. The older endpoint must encode to the selected ancestor ID line. M88 derives both roots from the endpoint frames, checks both snapshots and validates every diff row. The proof gives the exact successful length and NUL-delimited name-status bytes.

The [driver](../../chaindiff/diff.py) supports canonical HEAD~N for 0 through 31 on stable standalone loose SHA-1 repositories. [M88 bounds](../commitdiff/README.md) apply, including 128 regular files per side, two tree levels and 9,999-byte object bodies. Selection uses the [M90 buffers](../chaincheck/README.md) and two 41-byte arrays. The proof starts with the supplied tip. HEAD resolution, filesystem access, inflation, SHA-1 computation, packet framing, specifications and toolchain remain trusted. A stale supplied hash can misrepresent a frame. No replacement refs, grafts, shallow boundaries, packed objects or rename detection.

## Evidence

The [build](build.log) passed. Replacing frame validation with ancestry selection alone [failed the theorem](negative.log). The [final run](checked.log) matched all six executables to their verdicts. All 172 package hashes matched locally and 163 dependencies matched the public parent.

Six distinct comparisons matched the status and output of Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` using `git diff --no-renames --name-status -z HEAD~N HEAD --`. Cases included a merge, the root, detached HEAD, equal trees and nested raw names. The checker rejected the redirected parent, four middle frame faults, three endpoint substitutions and three malformed packets. Invalid selectors and a damaged subtree yielded no partial report. All 102 [upstream tests](upstream.log) passed on Git.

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
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck twolevel indexentry indexheader indexrecords stagediff revisiondiff treediff diffcheck leveldiff commits commitlink readhead commitdiff directref headref ancestor chaincheck historydiff chaindiff |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/chaindiff/check.sh negative
docker exec "$box" bash /rt/rattle/chaindiff/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck|twolevel|indexentry|indexheader|indexrecords|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commits|commitlink|readhead|commitdiff|directref|headref|ancestor|chaincheck|historydiff|chaindiff)/' evidence/chaindiff/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t6101-rev-parse-parents.sh` in the test directory.
The [check script](../../chaindiff/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
