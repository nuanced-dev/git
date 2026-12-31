# M87 · Verify a diff across two tree levels

Removing the same unchanged file from both snapshots leaves the visible diff unchanged. The [checker](../../leveldiff/src/lib.rt) catches this by checking both full snapshots against their loose tree frames before rendering any rows.

## Scope and trust

The total function accepts exactly the [specified relation](../../leveldiff/specs/Lib.antt). M86 verifies each root and its immediate subtrees, including all file paths and IDs. M77 checks the proposed rows against both ordered lists. The proof establishes the exact successful length and bytes. Equal IDs produce no output. Each change contributes A, D or M, NUL, raw path, NUL.

Each side supports at most 128 regular files across two tree levels. Each tree supports 128 entries and 9,999 body bytes. The caller supplies 128 reusable slots, a 41-byte path buffer, scratch buffers of at least 10,009 and 10,011 bytes, a 4,097-byte row buffer and at least 1,048,832 output bytes.

The [driver](../../leveldiff/diff.py) takes explicit tree IDs. It loads loose objects and proposes snapshots and rows. The proof checks those proposals but relies on the host for object retrieval, inflation and SHA-1 digests over complete frames. Packet framing, I/O, specifications and the toolchain remain trusted. The checker does not resolve revisions, open blobs or detect renames.

## Evidence

After fixing a [contract formatting error](syntax.log), the [build](build.log) passed. Removing verification of the second tree [broke the theorem](negative.log). The [tested executable](checked.log) matched its verdict. All 117 package input hashes matched locally, including 108 checked against the public parent.

The [disposable repository test](../../leveldiff/test.py) matched exit status and bytes for seven `git diff --no-renames --name-status -z` comparisons with Git `dec13ab65fd1479d0d70a320aeac692fd289dcf2`, including nested raw names and 256 changed paths. The checker rejected a shared omission, two ID substitutions and truncated, extended or reversed proposals. The driver refused deeper trees and returned no partial output for a corrupt subtree. All 124 [upstream tests](upstream.log) passed on Git.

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
COPYFILE_DISABLE=1 tar cf - loosepath oidcodec trees treesnapshot frames unframe looseread subtreecheck rebuild showfile treedirs dircheck rootcheck twolevel indexentry indexheader indexrecords stagediff revisiondiff treediff diffcheck leveldiff |
  docker exec -i -w /rt/rattle "$box" tar xf -
docker exec "$box" bash /rt/rattle/leveldiff/check.sh negative
docker exec "$box" bash /rt/rattle/leveldiff/check.sh
grep -E '^[0-9a-f]{64}  (blob|loosepath|oidcodec|trees|treesnapshot|frames|unframe|looseread|subtreecheck|rebuild|showfile|treedirs|dircheck|rootcheck|twolevel|indexentry|indexheader|indexrecords|stagediff|revisiondiff|treediff|diffcheck|leveldiff)/' evidence/leveldiff/checked.log |
  sed 's@  blob/@  @' | shasum -a256 -c -
```

Use the [test helper build](../commit-codec/README.md#replay) and run
`GIT_TEST_DEFAULT_HASH=sha1 sh t4000-diff-format.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t4035-diff-quiet.sh && GIT_TEST_DEFAULT_HASH=sha1 sh t3105-ls-tree-output.sh` in the test directory.
The [check script](../../leveldiff/check.sh) copies the checked executable and runs the temporary repository test.
Use only disposable repositories. This creates a private test repository.
