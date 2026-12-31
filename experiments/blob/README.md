# Verified Git object serialization

See [SPEC.md](SPEC.md) for the bounded profile and trust assumptions.
Run `bash experiments/blob/demo.sh` from the repository root to replay
the recorded four-milestone results. For a fresh Linux/amd64 Docker
environment run `bash experiments/blob/verify.sh` for B1 in a disposable
checkout. It requires network access for pinned build inputs and
overwrites B1 logs. The Git oracle uses dec13ab65fd1479d0d70a320aeac692fd289dcf2.
The [manifest](evidence/manifest.log) records the four checked builds.

## B1 · blob

[Git build](reference.sh) runs upstream t1007 unchanged in a disposable
Linux tree. [Upstream results](evidence/upstream.log) show 40 passes
including test 9 and four expensive skips. Only upstream tests exercise
object writes. The [differential harness](compare.py) invokes the compiled
Git binary without -w outside a repository. Its independent Python framing
oracle uses decimal formatting. The CLI adapter uses hashlib SHA-1 on the
[driver](main.rs) output. The [serializer](src/lib.rt) must meet the
[AnTT specification](specs/Lib.antt) using [automatic proofs](proofs/Lib.antt).

### Proof and review trail

The specification expands the base-ten positional formula for the four
possible widths. The total function `digit` reduces modulo ten before
narrowing. The total `join` borrows exactly the prefix it needs, splits
it at the header length and copies both pieces. The total `serialize`
postcondition equates the entire returned slice with the canonical list.
The caller supplies ten spare bytes. The separate `hash_agrees` lemma
transports this equality through any pure byte-list function by congruence.
It does not verify Python's invocation of hashlib or the hash implementation.

1. The [cold build](evidence/attempt2.log) checked dependencies and caught
   misplaced AnTT imports. The next [driver goal](evidence/caller.log)
   needed slice preconditions. A checked wrapper now supplies them.
2. The [initial verdict](evidence/initial/checked.log) still allowed an
   [abort](evidence/initial/boundary.log) for unsupported lengths outside
   the proof. The [first comparison](evidence/initial/comparison.log)
   rejected that behavior. The driver now exits 2 before calling the kernel
   for 10,000 or more bytes. It still buffers stdin before checking length.
3. [Checked executable](evidence/checked.log) includes source, compiler,
   theorem and verdict hashes. The executable is compared with the verdict
   before testing. The checker uses cached dependencies after warmup.
4. Duplicating the tens digit for two-digit lengths first surfaced on the
   [18-byte upstream example](evidence/earlier-mismatch.log). The dedicated
   control now uses ten bytes so an earlier discrepancy cannot mask the
   intended witness.

### B1 result · both gates passed

Run `bash experiments/blob/demo.sh` from the root for the offline
[recorded demo](evidence/demo.txt). Reviewed the replay against the source
logs, including the skips, verdict identity, decimal transitions, failing
digit and restored result. The script reproduced the transcript exactly.

- [Comparison](evidence/comparison.log) covered every length from 0 through
  9999 with seeded binary data plus 120 cases including literal examples,
  all byte values and decimal transitions. Every frame matched Python.
  Adapter output and status matched compiled Git for all 10,120 inputs.
  The first 120 also exercised the CLI subprocess. Length 10000 returned 2
  without output. Exhaustive length coverage does not exhaust byte strings.
- [Proof rejection](evidence/rejected.log) at the two-digit return and
  [unproved build](evidence/unproved.log) produced the expected
  [counterexample](evidence/mutation.log). The restored [verdict](evidence/rechecked.log)
  and [second run](evidence/restored.log) matched the originals. The two
  runs overlapped using byte-identical executables. The mutation ran from
  a separate file. Replay scripts run these steps sequentially.
### B2 · decode

[Kernel](decode/src/lib.rt) · [spec](decode/specs/Lib.antt) ·
[equality proof](decode/proofs/Lib.antt) · [verdict](evidence/decode.log) ·
[tests](decode/test.py) · [results](evidence/decode-tests.log)

The bounded decoder selects a tentative payload by total length (header
widths 7, 8, 9, 10). Requiring a byte-identical B1 re-encoding rejects
length gaps and alternate spellings. Scratch needs 10009 bytes. Discard
the second field on false. The [first goals](evidence/d1.log) needed a
[bridge](evidence/d2.log) from slice equality to list identity. The
same_bytes lemma supplied it. Total decode proves soundness on success.
Total round_trip calls the encoder then decoder and proves success and
payload identity for every supported payload. The injective lemma proves
equality of payloads given equal frames, independently of hashing.

Unlike Mochi's multi-kind codec this covers only B1's bounded blobs.
Unlike a first-NUL argument, total length determines a candidate boundary
before full frame validation. 81 accepted frames round-tripped and matched
Git IDs. 405 malformed frames returned 2 with no stdout. Git is the
independent ID oracle. Rejection concerns our wire grammar alone.

### Trees · ordered bodies

[Kernel](trees/src/lib.rt) · [model](trees/specs/Lib.antt) ·
[invariants](trees/proofs/Invariants.antt) · [preservation](trees/proofs/Lib.antt) ·
[driver](trees/main.rs) · [tests](trees/test.py)

The [ordering proof and trust report](evidence/ordering/README.md) covers
wire reconstruction, strictly ordered Git keys and distinct raw names for
every pair, including file and directory names separated by other entries.
[Download the offline replay](evidence/ordering/demo.html) or read the
[checked run](evidence/ordering/checked.log).

The earlier [body verdict](evidence/tree-body.log) and
[comparison](evidence/tree-body-tests.log) covered exact serialization
with ordering enforced by the adapter. The current adapter delegates
validation to the total serialize function after predicting buffer sizes.

### Milestone 6 · tree body round trips

The [reader](trees/read.rs) takes raw Git tree bodies on stdin. It returns
the original serializer's entry records. The [proof and trust report](evidence/tree-codec/README.md)
explains why decoding succeeds on serialized trees, how accepted bytes
are recovered exactly and why equal successful serializations imply equal
inputs. [Watch the offline replay](evidence/tree-codec/demo.html) or read
the [Git comparisons and executable verdicts](evidence/tree-codec/checked.log).

### Commits · root, single-parent and two-parent bodies

[Kernel](commits/src/lib.rt) · [model](commits/specs/Lib.antt) ·
[proofs](commits/proofs/Lib.antt) · [driver](commits/main.rs) ·
[verdict](evidence/commits.log) · [tests](commits/test.py) ·
[results](evidence/commit-tests.log)

Package `commits` takes 40 lowercase SHA-1 hex bytes for the tree,
one byte of parent count (0–2), that many 40-byte IDs in order,
two one-byte-length-prefixed identity lines (author then committer)
and the remaining message bytes. Identity lines are nonempty without
NUL or LF. The message excludes NUL. Maximum body size is 9999 bytes.
No additional headers, signatures, time normalization or ID resolution.

Total encode writes an exact-size body. A borrowed tail records where
each field ends. Associativity of append joins those field guarantees.
The [initial goals](evidence/c2.log) also motivated an explicit 48-byte
upper bound on a parent line. Python independently constructs expected
bodies and compares their framed SHA-1 values to compiled Git using
hash-object -t commit --stdin. 27 cases passed, including swapped parent
order and a 9999-byte body. Nine driver rejections passed.

The [first Git comparison](evidence/nul-in-commit.log) rejected an exact
serialization with a NUL message. The driver now excludes this byte and
the harness preserves Git's rejection as a negative test. Byte equality
does not prove semantic Git validity. Identity grammar, timestamps,
references and history are unchecked. The [commit reader](evidence/commit-codec/README.md) now recovers the exact fields and proves both round trips and injectivity.
The restricted fields follow the Silmaril
example with tighter parent and size limits.

## Shared object frames

[Milestone 8](evidence/frames/README.md) verifies the type, byte count and payload before compression for blobs, trees and commits.

[Milestone 9](evidence/unframe/README.md) proves that reading these frames recovers the original object type and payload.

## Loose objects

[Milestone 10](evidence/loosepath/README.md) maps full lowercase SHA-1 IDs to relative loose object paths and back.

[Milestone 11](evidence/looseread/README.md) reads bounded loose objects and checks the requested ID against the supplied digest.

[Milestone 12](evidence/loosewrite/README.md) prepares bounded loose blobs and requires exact inflated bytes before reuse.

[Milestone 13](evidence/treewrite/README.md) checks canonical tree bodies and prepares them for loose storage.

[Milestone 14](evidence/commitwrite/README.md) stores bounded commits and tests a complete merge history against Git.

## Object lookup

[Milestone 15](evidence/commitlink/README.md) follows one loose commit to its tree or either parent in stored order.

[Milestone 16](evidence/treelink/README.md) selects one file or directory by its exact name in a validated tree.

[Milestone 17](evidence/showfile/README.md) validates relative paths and reads file bytes from a loose commit.

## References

[Milestone 18](evidence/directref/README.md) checks direct loose branch names and reads their commit IDs.

[Milestone 19](evidence/headref/README.md) distinguishes symbolic and detached HEAD and resolves the current loose commit.

[Milestone 20](evidence/headfile/README.md) reads committed file bytes with `show HEAD:path --` in a bounded loose repository.

## Object ID representation

[Milestone 21](evidence/oidcodec/README.md) converts 20 raw bytes to 40 lowercase hex digits and back.

## Tree listings

[Milestone 22](evidence/listtree/README.md) emits exact nonrecursive `ls-tree -z` records for bounded loose trees.

## Index

[Milestone 23](evidence/indexheader/README.md) reads and writes the version 2 header and its 32-bit entry count.

[Milestone 24](evidence/indexentry/README.md) parses a stage-zero file entry and preserves the bytes that follow it.

[Milestone 25](evidence/indexrecords/README.md) checks the declared stage-zero entries in raw path order and preserves the suffix.

[Milestone 26](evidence/indexfile/README.md) validates optional extension framing and compares the index trailer with the supplied digest.

[Milestone 27](evidence/listfiles/README.md) prints the staged paths of a supported index with exact NUL separators.

[Milestone 28](evidence/liststage/README.md) includes the mode, full object ID and stage in each NUL-terminated index listing row.

[Milestone 29](evidence/indexencode/README.md) writes one stage-zero entry with the exact length flags and padding used by Git.

[Milestone 30](evidence/indexround/README.md) proves exact recovery of a synthetic index entry while preserving any bytes that follow.

[Milestone 31](evidence/indexsequence/README.md) writes a bounded sequence of synthetic index entries in strict path order.

[Milestone 32](evidence/indexpaths/README.md) excludes file and directory conflicts across all pairs of staged paths.

[Milestone 33](evidence/indexwrite/README.md) emits a complete version 2 index with a host-computed SHA-1 trailer.

[Milestone 34](evidence/indexinstall/README.md) checks an expected snapshot before replacing an index under lock.

[Milestone 35](evidence/indexsnapshot/README.md) recovers ordered stage-zero IDs and paths as input to the index writer.

[Milestone 36](evidence/indexupdate/README.md) inserts or replaces one staged ID and path while preserving unrelated entries.

[Milestone 37](evidence/addfile/README.md) stages one bounded regular worktree file by literal path.

[Milestone 38](evidence/flattree/README.md) writes a flat tree from staged regular files.

[Milestone 39](evidence/treegroup/README.md) finds the exact run of staged paths belonging to a directory.

[Milestone 40](evidence/nestedtree/README.md) writes nested trees from a bounded index snapshot.

[Milestone 41](evidence/makecommit/README.md) creates a bounded commit from one message and up to two explicit parents.

[Milestone 42](evidence/selfsnapshot/README.md) stages, commits and recovers the source of its own snapshot verifier.

[Milestone 43](evidence/refupdate/README.md) conditionally creates or replaces one direct loose branch.

[Milestone 44](evidence/advance/README.md) advances an attached branch and recovers staged sources through HEAD.

[Milestone 45](evidence/initrepo/README.md) creates a fresh private repository with a verified symbolic HEAD and fixed configuration.

[Milestone 46](evidence/rebuild/README.md) rebuilds a checked verifier package from source recovered through HEAD.

[Milestone 47](evidence/indexlookup/README.md) reads a staged blob by exact path after worktree edits or deletion.

[Milestone 48](evidence/stagediff/README.md) compares one staged regular path with HEAD and reports added, modified, deleted or unchanged.

[Milestone 49](evidence/workdiff/README.md) compares a tracked worktree file with its staged bytes and distinguishes empty files from deletions.

[Milestone 50](evidence/pathstatus/README.md) reports porcelain v1 status for one tracked regular path with untracked files hidden.

[Milestone 51](evidence/treefiles/README.md) lists file paths recursively under one bounded loose tree.

[Milestone 52](evidence/trackedpaths/README.md) merges file names from a loose tree and the index, including staged additions and deletions.

[Milestone 53](evidence/repostatus/README.md) emits repository-wide tracked porcelain v1 status for bounded snapshots.

[Milestone 54](evidence/unborn/README.md) checks tracked status before the first commit and through branch creation.

[Milestone 55](evidence/indexremove/README.md) removes one exact staged path while preserving unrelated entries and worktree files.

[Milestone 56](evidence/stagepath/README.md) stages literal edits and tracked deletions, distinguishing empty files from missing ones.

[Milestone 57](evidence/stagebatch/README.md) checks up to 16 literal paths and stages their changes with one index update.

[Milestone 58](evidence/batchcheck/README.md) independently checks that a proposed index contains exactly the requested changes.

[Milestone 59](evidence/checkedbatch/README.md) checks the original request and proposed staging result before index installation.

[Milestone 60](evidence/blobguard/README.md) reopens proposed loose blobs and checks their bytes against the captured files before staging.

[Milestone 61](evidence/selfstage/README.md) checks a complete recursive file listing and rebuilds from committed sources after mixed staging.

[Milestone 62](evidence/unstage/README.md) restores one staged path from HEAD while keeping worktree edits intact.

[Milestone 63](evidence/firstparent/README.md) checks a complete first-parent chain and prints up to 32 commit IDs from HEAD to the root.

[Milestone 64](evidence/ancestor/README.md) verifies the first-parent prefix for `HEAD~N` through distance 31 and returns the selected ID with LF.

[Milestone 65](evidence/ancestorfile/README.md) verifies `HEAD~N:path` parsing and checks historical blob reads against Git through reversed merges.

[Milestone 66](evidence/restorefrom/README.md) checks a literal staged restore against the selected ancestor distance, path and supplied source ID.

[Milestone 67](evidence/checkoutfile/README.md) verifies a staged file’s output path and bytes for a fresh private export.

[Milestone 68](evidence/checkoutall/README.md) checks every staged object ID and destination in index order before exporting the complete source tree.

[Milestone 69](evidence/stagebuild/README.md) checks a complete exported package against its expected source paths and bytes before rebuilding the checker.

[Milestone 70](evidence/readtree/README.md) checks a fresh index against ordered tree rows and compares the reconstructed tree ID with Git.

[Milestone 71](evidence/readhead/README.md) checks the tree selected from a loose HEAD commit and reconstructs a fresh index without changing worktree files.

[Milestone 72](evidence/headbuild/README.md) rebuilds a checked package from its committed sources after reconstructing a missing index from HEAD.

[Milestone 73](evidence/readancestor/README.md) checks a first-parent ancestor against its loose commit frame and reconstructs a fresh index from its tree.

[Milestone 74](evidence/revisionbuild/README.md) recovers two complete revisions and checks that each rebuilt executable accepts its own protocol byte.

[Milestone 75](evidence/revisiondiff/README.md) compares a literal path between a first-parent ancestor and HEAD, preserving raw name-status bytes.

[Milestone 76](evidence/treediff/README.md) verifies the complete ordered name-status report for supplied pairs of committed file IDs.

[Milestone 77](evidence/diffcheck/README.md) checks every proposed diff row against both supplied snapshots, including unchanged files.

[Milestone 78](evidence/flatsnapshot/README.md) checks a flat snapshot against the raw tree body, catching omissions shared by both sides of a comparison.

[Milestone 79](evidence/flatdiff/README.md) checks both flat tree bodies before emitting a complete name-status diff.

[Milestone 80](evidence/treesnapshot/README.md) checks each file and directory against a serialized tree, including its position, mode, raw name and object ID.

[Milestone 81](evidence/subtreecheck/README.md) checks a loose tree frame and its child listing against a requested object ID and host-supplied digest.

[Milestone 82](evidence/treeedge/README.md) follows one directory name from a parent tree to its verified child listing.

[Milestone 83](evidence/treedirs/README.md) verifies the complete ordered list of immediate directory names and IDs, including shared subtrees.

[Milestone 84](evidence/dircheck/README.md) verifies every immediate subtree frame and listing in one ordered batch.

[Milestone 85](evidence/rootcheck/README.md) passes the decoded root payload directly to the checker for all immediate subtrees.

[Milestone 86](evidence/twolevel/README.md) verifies the complete file list across a root and its immediate subdirectories.

[Milestone 87](evidence/leveldiff/README.md) verifies both complete two-level tree snapshots and emits the exact name-status diff.

[Milestone 88](evidence/commitdiff/README.md) verifies name-status output using the tree IDs decoded from both loose commits.

[Milestone 89](evidence/historydiff/README.md) verifies first-parent selection and the exact name-status diff against HEAD.

[Milestone 90](evidence/chaincheck/README.md) checks every first-parent body against its supplied loose commit frame before returning an ancestor ID.

[Milestone 91](evidence/chaindiff/README.md) checks every supplied first-parent frame before returning the exact diff against HEAD.

[Milestone 92](evidence/reviewbuild/README.md) reviews a two-file change and rebuilds both committed versions of the checker.

[Milestone 93](evidence/manifestdiff/README.md) checks the complete modification report against two ordered source manifests with identical paths.

[Milestone 94](evidence/reviewpair/README.md) checks both recovered source exports against one reviewed modification report.

[Milestone 95](evidence/byteedit/README.md) verifies a directed byte substitution and checks that every other byte stays unchanged.

[Milestone 96](evidence/reviewedit/README.md) verifies the direction and exact contents of both version edits across complete exports.

[Milestone 97](evidence/manifestguard/README.md) checks every ordered source path and its contents against supplied Git IDs and loose blob frames.

[Milestone 98](evidence/treesources/README.md) checks source contents against the complete file list from a two-level Git tree.

[Milestone 99](evidence/commitsources/README.md) checks the complete source snapshot against the tree named by a requested commit.

[Milestone 100](evidence/commitreview/README.md) checks a modification report against complete source snapshots from two explicit commits.

[Milestone 101](evidence/commitedit/README.md) checks two exact version changes across committed source snapshots.

[Milestone 102](evidence/parentedit/README.md) verifies that the edited commit names the supplied baseline as its sole parent.

[Milestone 103](evidence/parentbuild/README.md) checks both exports against a reviewed parent and child before rebuilding the two versions.

[Milestone 104](evidence/baselinebuild/README.md) compares the complete committed parent with a supplied source baseline before rebuilding.

[Milestone 105](evidence/branchtip/README.md) checks the expected branch and tip together even when two branches share a commit.

[Milestone 106](evidence/branchbuild/README.md) requires the reviewed child on the expected branch before rebuilding both exports.

[Milestone 107](evidence/pinnedbuild/README.md) checks the expected parent commit ID even when both source trees match.

[Milestone 108](evidence/commitmessage/README.md) checks the exact expected message bytes in a loose commit, including final newlines.

[Milestone 109](evidence/messagebuild/README.md) requires the full expected child message before rebuilding both reviewed revisions.

[Milestone 110](evidence/commitidentity/README.md) compares the recorded author and committer values in order, including time zones.

[Milestone 111](evidence/identitybuild/README.md) checks the recorded author and committer on the reviewed child before rebuilding both revisions.

[Milestone 112](evidence/indexabletree/README.md) rejects empty child trees that disappear from a fresh file-only index.

[Milestone 113](evidence/treebuild/README.md) checks for empty directories in both revisions before rebuilding the exported files.

[Milestone 114](evidence/treeindex/README.md) checks staged paths and raw object IDs against a two-level tree.

[Milestone 115](evidence/treeindexwrite/README.md) serializes a complete version 2 index from checked two-level tree entries.

[Milestone 116](evidence/treeinstall/README.md) checks a fresh index under lock and installs it without overwriting an existing file.

[Milestone 117](evidence/sourceinstall/README.md) checks every loose blob before installing a fresh index.

[Milestone 118](evidence/commitinstall/README.md) installs an index from the tree selected by an explicit commit.

[Milestone 119](evidence/branchinstall/README.md) checks the attached branch and expected tip before installing a fresh index.

[Milestone 120](evidence/indexreceipt/README.md) verifies installed index bytes against a fresh branch snapshot.

[Milestone 121](evidence/exportreceipt/README.md) checks the complete exported file list and installed index against one branch snapshot.

## M122 · Check the recovered package before rebuilding

[Evidence and replay](evidence/receiptbuild/README.md) cover the expected source manifest, installed branch index and exported files, followed by fresh builds of both revisions.

## M123 · Recover an index from a first-parent ancestor

[Evidence and replay](evidence/ancestorinstall/README.md) cover the verified commit prefix, selected snapshot, fresh index and merge-parent challenge.

## M124 · Check files recovered from an ancestor

[Evidence and replay](evidence/ancestorreceipt/README.md) cover the attached branch, first-parent history, installed index, expected sources and observed export.

## M125 · Pin both revisions before rebuilding

[Evidence and replay](evidence/ancestorbuild/README.md) cover exact commit IDs, ancestor recovery and fresh builds of both recovered checker versions.

## M126 · Check copied build inputs

[Evidence and replay](evidence/buildinputs/README.md) cover the final package directories for both pinned revisions, four changes after copying and observations before and after compilation.

## M127 · Rebuild the branch checker from Git

[Evidence and replay](evidence/tipbuild/README.md) cover the recovered branch checker package, its rebuilt executable, the original tests and a second observation of the branch.

## M128 · Rebuild the installer and its own index

[Evidence and replay](evidence/installbuild/README.md) cover the recovered installer, a second fresh installation for its own package and a valid substitute index.

## M129 · Rebuild checkout and export its own sources

[Evidence and replay](evidence/exportbuild/README.md) cover a fresh checkout build, a second export of the nine committed package files and four changes to the output.

## M130 · Rebuild the installer and checkout tool twice

[Evidence and replay](evidence/pairbuild/README.md) show how the first rebuilt pair recovers both packages for another build. Both build directories must match the committed files.

## M131 · Rebuild the index encoder alongside the installer and checkout tool

[Evidence and replay](evidence/encoderbuild/README.md) cover two generations of three packages, the missing encoder control and comparison with independent Git exports.

## M132 · Rebuild the single-file checkout helper

[Evidence and replay](evidence/helperbuild/README.md) cover two generations of four tools, checkout with a missing helper and comparison of the copied replay sources with the pinned package.

## M133 · Rebuild the index snapshot helper

[Evidence and replay](evidence/snapshotbuild/README.md) cover two generations of five tools, checkout with missing helpers and verification of both replay directories against the pinned package.

## M134 · Rebuild the loose object reader

[Evidence and replay](evidence/readerbuild/README.md) cover two generations of six tools, checkout with a missing reader and fresh checks of the replay sources before recovery.

## M135 · Compare executable bytes with the saved verdict

[Evidence and replay](evidence/verdictbuild/README.md) cover all six packages across two generations and test byte changes, truncation and executable substitution before use.

## M136 · Check the complete set of six tools

[Evidence and replay](evidence/toolset/README.md) cover fixed names, exact file bytes and coordinated omissions or reorderings in the candidate and verdict lists.

## M137 · Bind each executable to its role

[Evidence and replay](evidence/setbuild/README.md) cover two generations of six tools. Each selected executable must match its role in the complete list checked against retained verdicts.

## M138 · Check the approved source package for each role

[Evidence and replay](evidence/rolebuild/README.md) show how a matching executable and verdict can accompany the wrong sources. The selected role now determines which approved source list must match.

## M139 · Pin each tool to a source commit

[Evidence and replay](evidence/rolepin/README.md) test whether switching a tool and its source approval together can pass under the original commit pins.

## M140 · Fix all six fixture commits

[Evidence and replay](evidence/fixedroles/README.md) cover coordinated policy swaps and edits to unselected pins. The checker requires all six fixture IDs on every call.

## M141 · Resolve paths in the real experiments tree

[Evidence and replay](evidence/treepath/README.md) show literal tree-relative ID lookup and loose blob recovery from Git Verified's own committed files, including the complete checkoutall package.

## M142 · Read larger source files by path

[Evidence and replay](evidence/largeblob/README.md) cover five-digit loose blob reads through 99,999 bytes, including the tree decoder source and all 23 oversized non-evidence files under the tested blob directory.

## M143 · Write larger source blobs

[Evidence and replay](evidence/largewrite/README.md) cover raw stdin writes through 99,999 bytes, including an edited copy of the tree decoder read back by Git.

## M144 · Stage the tree decoder package

[Evidence and replay](evidence/largeadd/README.md) cover adding all 14 files and replacing the largest one. Git read back the edit and reproduced the original tree after restoration.

## M145 · Write the decoder package tree

[Evidence and replay](evidence/largelevel/README.md) show Git Verified writing the original, edited and restored trees from its staged package, with raw index IDs checked against loose blobs through 99,999 bytes.

## M146 · Create commits from the staged package

[Evidence and replay](evidence/stagedcommit/README.md) compare the original decoder, a one-file edit and its restoration with Git. Commit creation leaves the index and refs alone.

## M147 · Advance a branch from staged decoder edits

[Evidence and replay](evidence/stagedbranch/README.md) show a disposable main branch created and advanced twice from the decoder package. Git confirmed all three tips and read the staged source through HEAD.

## M148 · Read committed paths through HEAD

[Evidence and replay](evidence/headpath/README.md) cover literal HEAD path lookup and blob reads across three decoder commits, including a staged edit and a different worktree edit.

## M149 · Read earlier versions by path

[Evidence and replay](evidence/ancestorpath/README.md) cover first-parent ID and content lookup after restoring the original tree decoder. The previous commit still exposes the edit.

## M150 · Stage an earlier decoder without losing working edits

[Evidence and replay](evidence/largerestore/README.md) show a literal staged restore from HEAD~1 and HEAD~2 in an isolated copy of the decoder package.

## M151 · Export the staged decoder

[Evidence and replay](evidence/largecheckout/README.md) compare one-file checkout into a fresh output directory with Git when HEAD, the index and the working file all differ.

## M152 · Export the whole staged decoder package

[Evidence and replay](evidence/largeexport/README.md) compare a single checkout-index --all export with Git across all 14 package files, including the staged historical decoder.

## M153 · Rebuild the staged tree reader and writer

[Evidence and replay](evidence/decoderbuild/README.md) trace the decoder package from a staged restore through checkout and a fresh build to comparisons on its own Git tree objects.

## M154 · List earlier trees recursively

[Evidence and replay](evidence/recursivetree/README.md) compare NUL-delimited file listings across a merge, the public experiments snapshot, the decoder package and an empty tree.

## M155 · Compare successive source snapshots

[Evidence and replay](evidence/recursivediff/README.md) cover recursive name-status output across the public experiments trees before and after the recursive listing change.

## M156 · Create a full experiments index

[Evidence and replay](evidence/bigindex/README.md) compare fresh read-tree indexes from two experiments snapshots with Git, including 2,349 paths in 19 batches.

## M157 · List every staged experiments path

[Evidence and replay](evidence/bigstage/README.md) compare ls-files -sz on Git and Git Verified indexes, including 2,349 staged paths in 19 batches.

## M158 · Review staged experiments changes

[Evidence and replay](evidence/bigcached/README.md) compare diff --cached --no-renames --name-status -z against Git on two full experiments snapshots and an empty tree.

## M159 · Replace one staged decoder ID

[Evidence and replay](evidence/bigreplace/README.md) compare update-index --cacheinfo with Git on the 2,349-entry experiments index, including exact restoration while preserving an unstaged edit.

## M160 · Stage a working decoder edit

[Evidence and replay](evidence/bigadd/README.md) compare literal add with Git on the 2,349-entry experiments index, including loose blob creation and restoration from the working file.

## M161 · Add a new source file to the full index

[Evidence and replay](evidence/biginsert/README.md) compare literal add of M160’s own implementation against Git, bringing the experiments index to 2,350 staged paths.

## M162 · Remove a staged path and preserve working edits

[Evidence and replay](evidence/bigremove/README.md) compare update-index --force-remove with Git for a newly staged implementation and a tracked decoder in the full experiments index.

## M163 · Write the full experiments tree

[Evidence and replay](evidence/bigtree/README.md) compare write-tree --missing-ok against Git in separate empty object stores before and after staging the M160 implementation.

## M164 · Check staged objects before writing trees

[Evidence and replay](evidence/presenttree/README.md) compare ordinary write-tree on two public experiments indexes, including failure when the final staged object is missing.

## M165 · Create a child commit from the full index

[Evidence and replay](evidence/bigcommit/README.md) compare a staged 2,350-path snapshot with Git write-tree and commit-tree. The attached branch stays at the parent.

## M166 · Advance the branch to the staged child

[Evidence and replay](evidence/bigadvance/README.md) compare a conditional update of an attached loose branch with Git after adding a source file to the full experiments index.

## M167 · Compare a working file with the full index

[Evidence and replay](evidence/bigwork/README.md) compare literal name-status output for the tree decoder before and after staging an edit, including empty, binary and deleted files.

## M168 · Report staged and working changes together

[Evidence and replay](evidence/bigstatus/README.md) compare both porcelain v1 status columns for the tracked tree decoder in the full experiments index.

## M169 · Report added and removed files in status

[Evidence and replay](evidence/bigchanges/README.md) compare porcelain v1 output for multiple literal paths, including new staged sources and a staged deletion with working edits still on disk.

## M170 · Check status for a whole directory

[Evidence and replay](evidence/dirstatus/README.md) compare literal directory status for the decoder package, overlapping selections and a similarly named sibling.

## M171 · List tracked files in selected directories

[Evidence and replay](evidence/dirfiles/README.md) compare NUL-delimited names and stage records for literal paths in the experiments index.

## M172 · Export staged files from a list of names

[Evidence and replay](evidence/dircheckout/README.md) compare the staged decoder package exported from NUL-delimited input against Git while keeping a local edit intact.

## M173 · Rebuild the decoder from the staged directory

[Evidence and replay](evidence/dirbuild/README.md) check the staged package against its export and build directory, then exercise the recovered tree reader and writer.

## M174 · Stage multiple tracked edits in one update

[Evidence and replay](evidence/multiadd/README.md) compare three staged changes across two batches of the experiments index and check that a missing final file leaves the index intact.

## M175 · Unstage selected edits while keeping working files

[Evidence and replay](evidence/multirestore/README.md) compare a selective restore from HEAD across two index batches, then unstage the remaining decoder edit.

## M176 · Stage new files alongside tracked edits

[Evidence and replay](evidence/mixedadd/README.md) compare one index replacement adding two staging sources and editing three tracked files with Git.

## M177 · Unstage new files alongside tracked edits

[Evidence and replay](evidence/mixedrestore/README.md) show one new file and one tracked edit leaving the index together while newer working edits survive.

## M178 · Stage tracked edits and deletions in a directory

[Evidence and replay](evidence/trackedupdate/README.md) compare a literal directory update with Git while excluding a new file and an edit outside the decoder package.

## M179 · Unstage deletions and edits together

[Evidence and replay](evidence/restoredeleted/README.md) show how restoring selected HEAD rows to the index leaves a script deleted on disk and preserves working edits.

## M180 · Unstage additions, edits and deletions together

[Evidence and replay](evidence/restoreall/README.md) show a single staged restore across three change types while leaving an unselected decoder edit staged.

## M181 · Unstage a directory while keeping outside edits staged

[Evidence and replay](evidence/dirrestore/README.md) compare a literal directory restore with Git on the decoder package and check that an unrelated change stays staged.

## M182 · Restore a staged directory from an earlier commit

[Evidence and replay](evidence/pastrestore/README.md) compare restoring a package absent from the parent and a site file with different contents in that parent.

## M183 · Restore the whole index from an earlier commit

[Evidence and replay](evidence/rootrestore/README.md) compare full-index restores from a parent snapshot, an empty ancestor and the current tip with a local edit on disk.

## M184 · Keep unchanged file metadata during a staged restore

[Evidence and replay](evidence/statrestore/README.md) compare complete version 2 index records with Git after restoring the parent and returning to the current tip.

## M185 · Preserve outside index records during directory restores

[Evidence and replay](evidence/statdirectory/README.md) compare complete version 2 index records with Git while restoring two directories in turn.

## M186 · Restore one staged file while preserving sibling records

[Evidence and replay](evidence/statfile/README.md) compare Git version 2 index records during single-file restores from two commits.

## M187 · Replace one staged object ID in a Git index

[Evidence and replay](evidence/statreplace/README.md) compare complete index records with Git after same-ID and changed-ID cacheinfo updates.

## M188 · Stage a tracked edit with observed file metadata

[Evidence and replay](evidence/statadd/README.md) compare the staged decoder and every version 2 index record with Git.

## M189 · Add a new source file to a Git index

[Evidence and replay](evidence/statinsert/README.md) compare the insertion of M188’s Rattle source and subsequent edits with Git.

## M190 · Stage new files and edits in one Git index update

[Evidence and replay](evidence/statmixed/README.md) compare two new files and one tracked edit with Git across 2,351 index entries.

## M191 · Update a tracked directory in a populated Git index

[Evidence and replay](evidence/statupdate/README.md) compare directory-wide `add -u` with Git on the decoder package.

## M192 · Stage additions, edits and deletions in one directory

[Evidence and replay](evidence/statall/README.md) compare directory-wide `add -A` with Git on the decoder package.

## M193 · Report untracked files in a directory

[Evidence and replay](evidence/allstatus/README.md) compare NUL-delimited porcelain status before and after staging the decoder directory, including a staged deletion that reappears as an untracked file.

## M194 · Group new directories in default status

[Evidence and replay](evidence/normalstatus/README.md) show how staging a new directory changes the next untracked file from a grouped entry to an individual path.

## M195 · Include the attached branch in directory status

[Evidence and replay](evidence/branchstatus/README.md) compare the branch header and directory changes before and after staging and on two branches at the same commit.

## M196 · Print the current branch

[Evidence and replay](evidence/currentbranch/README.md) cover symbolic HEAD before and after the first commit and silent success on two detached snapshots.

## M197 · Read a linked worktree’s branch

[Evidence and replay](evidence/linkedbranch/README.md) compare attached, detached and unborn branch output in two disposable linked worktrees while the primary checkout stays on main.

## M198 · List a linked worktree’s staged files

[Evidence and replay](evidence/linkedstage/README.md) compare independent staged listings at adjacent snapshots before and after a removal in one worktree.

## M199 · Read staged blobs from linked worktrees

[Evidence and replay](evidence/linkedshow/README.md) compare the staged decoder across two linked indexes sharing a loose object store while a separate edit remains on disk.

## M200 · Export a staged package from linked worktrees

[Evidence and replay](evidence/linkedcheckout/README.md) compare the decoder package exported from two independent indexes while the working edit stays on disk.

## M201 · Rebuild both tree tools from a staged linked export

[Evidence and replay](evidence/linkedbuild/README.md) trace the decoder package from a linked index to a fresh build, then use its reader and writer on the package’s own Git trees.

## M202 · Resolve HEAD in a linked worktree

[Evidence and replay](evidence/linkedhead/README.md) cover attached and detached revision lines, a shared branch move and an unborn branch on two public experiments snapshots.

## M203 · Resolve a linked worktree’s root tree

[Evidence and replay](evidence/linkedtree/README.md) cover attached and detached HEAD, a shared branch move, an unborn branch and refusals for missing or damaged objects.

## M204 · Read committed files in a linked worktree

[Evidence and replay](evidence/linkedpath/README.md) compare `git show HEAD:path` with the checked reader across a shared branch move and divergent staged and working copies of the decoder.

## M205 · Check one tracked file in a linked worktree

[Evidence and replay](evidence/linkedstatus/README.md) compare porcelain v1 status for the decoder in two linked checkouts with independent Git-generated indexes.

## M206 · Stage a tracked edit in a linked worktree

[Evidence and replay](evidence/linkedadd/README.md) cover staging and restoring the decoder in the review index while preserving the primary and detached indexes.

## M207 · Unstage one tracked edit in a linked worktree

[Evidence and replay](evidence/linkedrestore/README.md) compare the restored index with Git after staging the decoder and editing the working file again.

## M208 · Write the linked index as a tree

[Evidence and replay](evidence/linkedwrite/README.md) compare a linked checkout’s staged tree with Git after a second decoder edit changes the working copy.

## M209 · Create a child from a linked worktree

[Evidence and replay](evidence/linkedcommit/README.md) compare a child built from the linked index with Git in a separate object store, without moving refs.

## M210 · Advance the linked checkout’s attached branch

[Evidence and replay](evidence/linkedadvance/README.md) compare a conditional branch update in a disposable linked checkout with Git in a separate repository.

## M211 · First-parent history in linked worktrees

[Evidence and replay](evidence/linkedancestor/README.md) compare attached and detached `HEAD~N` lookups with Git, including requests beyond the root.

## M212 · Read a historical file in a linked checkout

[Evidence and replay](evidence/linkedhistory/README.md) compare `show HEAD~N:path` with Git across adjacent site revisions and a file added at the tip.

## M213 · Restore a staged file from linked history

[Evidence and replay](evidence/linkedpast/README.md) compare the complete linked index records after restoring the site build script from the parent and then the tip.

## M214 · Compare a staged file with linked history

[Evidence and replay](evidence/linkeddiff/README.md) compare the NUL-delimited cached diff for the site build script against the linked tip and its parent.

## M215 · Compare the full linked index with a historical tree

[Evidence and replay](evidence/linkedcached/README.md) compare additions, modifications and deletions across adjacent public experiments snapshots.

## M216 · Populate a missing linked index

[Evidence and replay](evidence/linkedread/README.md) compare complete stage listings and reconstructed tree IDs with Git for the tip and its parent.

## M217 · Populate working files from a checked linked index

[Evidence and replay](evidence/linkedpopulate/README.md) compare the decoder package and site build script at their working paths with Git’s checkout.

## M218 · Select linked checkout paths from checked stage rows

[Evidence and replay](evidence/linkedfiles/README.md) show checked read-tree, ls-files and checkout-index populating the decoder and site script without Git supplying the request list.

## M219 · Rebuild both tree tools from a checked linked checkout

[Evidence and replay](evidence/linkedrebuild/README.md) follow the decoder package from a missing linked index through checkout, manifest verification and a fresh build of both tools.

## M220 · Stage and unstage a decoder edit in a checked linked checkout

[Evidence and replay](evidence/linkededit/README.md) trace the decoder through five status observations and compare the complete stage listing with an independent Git index at checkout, add and restore.

## M221 · Commit the staged decoder and keep the next edit in the working file

[Evidence and replay](evidence/linkedcycle/README.md) follow a disposable linked worktree from a missing index to a child commit, then compare the committed decoder with its staged and working versions.

## M222 · Check out the committed decoder in a fresh linked worktree

[Evidence and replay](evidence/linkedrecheckout/README.md) compare the new package with Git and check that the original unstaged edit stays in its own worktree.

## M223 · Rebuild both tree tools from the freshly committed decoder package

[Evidence and replay](evidence/linkedbootstrap/README.md) follow the staged package through commit, a fresh linked checkout and a rebuild of the reader and writer, including comparisons with the child’s Git trees.

## M224 · Create an empty detached worktree with checked metadata

[Evidence and replay](evidence/linkedcreate/README.md) compare two new worktrees with Git, including the absolute links, detached HEAD, shared directory record and worktree listing.

## M225 · Attach an existing branch to a new worktree

[Evidence and replay](evidence/linkedattach/README.md) compare two registrations with Git and check that the primary and sibling branches cannot be checked out twice.

## M226 · Register two worktrees and stage and restore a decoder edit

[Evidence and replay](evidence/linkedsetup/README.md) follow an attached checkout and its detached sibling from registration through two edits and an unstage, with Git comparisons at each step.

## M227 · Create a local branch at HEAD and attach it in a new worktree

[Evidence and replay](evidence/newbranch/README.md) compare the new loose ref, branch listing and attached worktree with an independent Git copy of the experiments repository.

## M228 · Create a branch and register its worktree in one command

[Evidence and replay](evidence/linkednew/README.md) compare a new branch and linked worktree against Git and check both destinations before creation.

## M229 · Read every oversized blob in the experiments snapshot

[Evidence and replay](evidence/wideblob/README.md) compare the 154 files beyond the previous five-digit limit against Git and exercise the six- and seven-digit boundaries.

## M230 · Check out all 2,349 files from a fresh linked index

[Evidence and replay](evidence/linkedall/README.md) compare the complete experiments snapshot with Git by relative path, file contents and permission bits, including all 154 oversized files.

## M231 · Create a branch and populate its worktree in one command

[Evidence and replay](evidence/linkedfull/README.md) compare a full linked checkout of the experiments snapshot with an independent Git worktree, from the branch ref through every file.

## M232 · Populate a detached worktree at the primary revision

[Evidence and replay](evidence/linkeddetach/README.md) compare the detached HEAD, index and entire experiments checkout with an independent Git worktree.

## M233 · Populate a linked worktree from an existing branch

[Evidence and replay](evidence/linkedexisting/README.md) compare a checkout one commit behind main with an independent Git checkout of the same branch.

## M234 · Commit a staged decoder edit from a full checkout

[Evidence and replay](evidence/fullcycle/README.md) trace the checkout root through the parent of a new commit and compare its staged content with the later working edit.

## M235 · List attached and detached worktrees

[Evidence and replay](evidence/worktreelist/README.md) compare NUL-delimited records with Git on the same repository before and after moving a branch.

## M236 · Lock a linked worktree and list the reason

[Evidence and replay](evidence/worktreelock/README.md) compare marker files and NUL-delimited listings with Git on an attached worktree and a detached one.

## M237 · Unlock one linked worktree at a time

[Evidence and replay](evidence/worktreeunlock/README.md) compare two successive unlocks with Git and test refusal of changed or replaced markers.

## M238 · Create a locked worktree on a new branch

[Evidence and replay](evidence/lockedadd/README.md) compare registration without checkout, explicit and default lock reasons and independent unlocks with Git.

## M239 · Check out all files on a new locked branch

[Evidence and replay](evidence/lockedfull/README.md) compare the complete index, working files, modes, lock and subsequent unlock with Git.

## M240 · Create a branch at an earlier commit

[Evidence and replay](evidence/pastbranch/README.md) compare new branch refs at three depths and attach a linked worktree to the parent snapshot.

## M241 · Check out an earlier commit on a new linked branch

[Evidence and replay](evidence/pastworktree/README.md) compare the branch, linked HEAD, entire index and working files against a separate Git checkout of the parent.

## M242 · Resolve shared branches from a linked worktree

[Evidence and replay](evidence/linkedref/README.md) compare the primary and attached branch IDs, an absent branch and a shared ref that moves and returns.

## M243 · Resolve shared branch trees

[Evidence and replay](evidence/linkedreftree/README.md) compare root tree IDs from a linked worktree as a branch moves and exercise recovery after a substituted commit.

## M244 · Compare two shared branches

[Evidence and replay](evidence/linkedrefdiff/README.md) compare recursive name-status output with Git in both directions from a linked worktree without an index.

## M245 · Read committed files across shared branches

[Evidence and replay](evidence/linkedrefshow/README.md) compare changed source, an added file and a binary blob against Git while preserving a local draft.

## M246 · Restore a staged file from another branch

[Evidence and replay](evidence/linkedrefrestore/README.md) compare two staged restores with Git while preserving the working draft and primary index.

## M247 · Compare a linked index with either shared branch

[Evidence and replay](evidence/linkedrefcached/README.md) show how staging the site source from main changes the complete staged diff against each branch.

## M248 · Populate a linked index from another branch

[Evidence and replay](evidence/linkedrefread/README.md) compare the new index with Git and show the staged changes against both branches.

## M249 · Stage an absent file from another branch

[Evidence and replay](evidence/linkedrefinsert/README.md) compare inserting a Rust source file with Git while preserving an independent working draft.

## M250 · Unstage a file absent from the source branch

[Evidence and replay](evidence/linkedrefremove/README.md) show the index returning to its original listing while a local draft remains on disk.

## M251 · Stage a replacement and addition under one index lock

[Evidence and replay](evidence/linkedrefpair/README.md) compare both staged files with Git and show that a missing second path leaves the original index unchanged.

## M252 · Unstage a replacement and addition under one index lock

[Evidence and replay](evidence/linkedrefundo/README.md) show a two-file staged round trip that recovers the original listing and keeps both drafts.

## M253 · Write a tree and check both staged files

[Evidence and replay](evidence/linkedpairtree/README.md) compare the written tree with Git in a separate object store and read back both staged sources.

## M254 · Create a child from the paired tree and linked parent

[Evidence and replay](evidence/linkedpaircommit/README.md) compare the child with an independent Git commit and read back the staged sources without moving refs.

## M255 · Advance the linked branch to the paired child

[Evidence and replay](evidence/linkedpairadvance/README.md) compare the paired commit and branch update with Git while preserving both drafts and the primary checkout.

## M256 · Recover both committed files in a detached worktree

[Evidence and replay](evidence/linkedpaircheckout/README.md) compare two recovered files with their staged and committed bytes and check that both original drafts survive.

## M257 · Report two tracked files in path order

[Evidence and replay](evidence/linkedpairstatus/README.md) compare NUL-delimited status records in both argument orders across staged edits, working changes and deletion.

## M258 · Stage two tracked edits under one linked index lock

[Evidence and replay](evidence/linkedpairadd/README.md) compare both staged files and every linked index record with Git, including status before and after staging.

## M259 · Unstage two tracked edits and keep both working drafts

[Evidence and replay](evidence/linkedpairrestore/README.md) compare both index replacements with Git while keeping the later working versions of the site and Rust files.

## M260 · Write a tree from two staged edits and exclude later drafts

[Evidence and replay](evidence/linkededittree/README.md) compare the complete tree with Git and check that both stored files match the staged edits while later drafts remain on disk.

## M261 · Create a child of the attached branch from two staged edits

[Evidence and replay](evidence/linkededitcommit/README.md) compare the child with an independent Git commit and check that both working drafts and all refs remain unchanged.

## M262 · Advance the linked branch while keeping two later drafts

[Evidence and replay](evidence/linkededitadvance/README.md) compare the two-file child and branch update with Git and show both staged changes becoming working-only edits.

## M263 · Check out both staged edits and compare the two worktrees

[Evidence and replay](evidence/linkededitcheckout/README.md) compare the two recovered files with Git and check that both later drafts remain in the original worktree.

## M264 · Report status for a variable selection of tracked paths

[Evidence and replay](evidence/linkedmultistatus/README.md) compare ordered porcelain status with Git across clean, staged, modified and deleted files.

## M265 · Report tracked changes inside a linked directory

[Evidence and replay](evidence/linkeddirstatus/README.md) compare status for the tree codec directory with Git, including nested edits and a missing working file.

## M266 · Report staged deletions even when working copies remain

[Evidence and replay](evidence/linkeddeletedstatus/README.md) compare directory status with Git after removing tracked files from the index while retaining, editing or deleting their working copies.

## M267 · Report newly staged files alongside edits and deletions

[Evidence and replay](evidence/linkedaddedstatus/README.md) compare new staged files with Git after edits and working deletions in the same directory.

## M268 · Stage a new file in a linked worktree and verify its stored bytes

[Evidence and replay](evidence/linkedinsert/README.md) compare all stage records and follow a binary addition through a later edit and deletion.

## M269 · Unstage a new linked file and keep the later working draft

[Evidence and replay](evidence/linkedunstage/README.md) compare the original and restored stage listings with Git and check the untracked draft byte for byte.

## M270 · List untracked files before staging and after restoring a draft

[Evidence and replay](evidence/linkedothers/README.md) compare four untracked listings with Git through staging and restoring a binary draft.

## M271 · Report tracked changes and untracked files in one linked directory

[Evidence and replay](evidence/linkedallstatus/README.md) compare tracked and untracked status records through staging, editing and unstaging.
