# M88 · Compare two loose commits

The [verified function](../../commitdiff/src/lib.rt) decodes both commits and uses their tree IDs directly. A caller cannot select a different tree by changing a snapshot or supplying a separate root ID.

## Scope and trust

Success is equivalent to the [specified relation](../../commitdiff/specs/Lib.antt) for typed inputs and sufficient buffers. M71 checks each commit frame, path and supplied digest. M87 checks both complete two-level snapshots and every proposed row. The proof gives the exact output length and bytes. Equal IDs emit nothing. Each change emits A, D or M followed by NUL, raw path and NUL.

The [driver](../../commitdiff/diff.py) takes two full lowercase SHA-1 commit IDs and a trusted loose object directory. It proposes tree packets using the first header of each commit. The proof covers the final selection and comparison. Object retrieval, inflation, SHA-1 computation, packet framing, I/O, specifications and toolchain remain trusted. The driver skips blob contents and does no revision resolution or rename detection.

The M7 commit profile and [M87 bounds](../leveldiff/README.md) apply, including 128 regular files per side, at most two tree levels and 9,999 bytes per object body. The caller provides 128 slots, 41 path bytes, scratch space of at least 10,009 and 10,011 bytes, a 4,097-byte row buffer and at least 1,048,832 output bytes.

## Evidence

The [build](build.log) passed. Reusing the first commit's tree for both sides [failed the theorem](negative.log). The [tested executable](checked.log) matched the verdict. All 136 package input hashes matched locally and 127 dependencies matched the public parent.

The [fixture](../../commitdiff/test.py) matched all nine comparisons against Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2` using `git diff --no-renames --name-status -z OLD NEW --`. Cases include both parents of a merge, identical trees, nested raw names and 256 changes. Tree swaps, shared omissions, altered IDs, wrong type, damaged subtrees and malformed proposals failed without partial output. All 69 [upstream tests](upstream.log) passed on Git.

The [initial challenge](stale.log) changed a message while supplying the original digest. The checker accepted that input. The final test reproduces this limit, then recomputes the digest as the driver does and confirms rejection under the original ID.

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
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck twolevel indexentry indexheader indexrecords stagediff revisiondiff treediff diffcheck leveldiff commits commitlink readhead commitdiff |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/commitdiff/check.sh negative
docker exec "$box" bash /rt/rattle/commitdiff/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck|twolevel|indexentry|indexheader|indexrecords|stagediff|revisiondiff|treediff|diffcheck|leveldiff|commits|commitlink|readhead|commitdiff)/' evidence/commitdiff/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t1100-commit-tree-options.sh` in the test directory.
The [check script](../../commitdiff/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
