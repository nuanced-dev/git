import { execFileSync } from 'node:child_process';
import { cpSync, writeFileSync } from 'node:fs';
import assert from 'node:assert/strict';

const first = '57a59897fcd2e18ec0d66c26899a931b4ef13caf';
const current = process.env.VERCEL_GIT_COMMIT_SHA || execFileSync('git', ['rev-parse', 'HEAD'], { encoding: 'utf8' }).trim();
const latest = current;
const trees = '601f133461e691c39bc36e9bd554b78c8a1c9bef';
const source = 'https://github.com/nuanced-dev/git';
const file = (rev, path) => `${source}/blob/${rev}/experiments/blob/${path}`;

// Newest first. Use current for same-commit evidence.
const log = [
  ['Populate a linked index from another branch.', latest, 'linkedrefread/README.md'],
  ['Compare a linked index with either shared branch.', 'b89b35e63149d39730b7792a2bfffd6eaf8180a8', 'linkedrefcached/README.md'],
  ['Restore a staged file from another branch.', '3527bdc6f4ea61feb4cf5e50e09edcfd135cc88f', 'linkedrefrestore/README.md'],
  ['Read a file from either branch in a linked worktree.', '4f4b42eac803e07d0548df5d25f5ad29a4937f1a', 'linkedrefshow/README.md'],
  ['Compare complete branches from a linked worktree.', 'fdc436a30316db8534737a039a8597fa8d07e1b1', 'linkedrefdiff/README.md'],
  ['Resolve shared branches to root trees from a linked worktree.', '5a77fd484ba1def8c5b9144a5ab6540c193136c1', 'linkedreftree/README.md'],
  ['Resolve shared branch refs from a linked worktree.', '6a3b82b0630613279e6dfe7aa6231c4799bc5dcc', 'linkedref/README.md'],
  ['Check out an earlier commit on a new linked branch.', '7c42f38b9489af2969abd86bad8e662407fc84ef', 'pastworktree/README.md'],
  ['Create a branch at an earlier commit and attach a worktree.', 'ecba87950c58bc10a01fb8b80371423d99a8448f', 'pastbranch/README.md'],
  ['Check out all files on a new locked branch.', 'a2b7bbc12862ca487de0348884f96d47d8a4d3cd', 'lockedfull/README.md'],
  ['Create a locked worktree on a new branch without checking out files.', 'bf27a7b43ba4ffba80a2c9cc2fb5c3ed79afe2b6', 'lockedadd/README.md'],
  ['Unlock one worktree while preserving the other lock.', 'a2462beaade99746f494da972a84682bca62f8c9', 'worktreeunlock/README.md'],
  ['Lock a linked worktree and show its reason in the listing.', 'b5c56e2ff084e4939ee06c87e3806bf3056fd28c', 'worktreelock/README.md'],
  ['List primary, attached and detached worktrees with NUL separators.', '9d25db755579550cf09ba406cb11ae642f54cab7', 'worktreelist/README.md'],
  ['Commit the staged decoder edit from a full checkout and keep the next edit local.', '9a08fae24d3e1894e65dad8c8e84523b620b5fa8', 'fullcycle/README.md'],
  ['Populate a worktree from an existing branch behind main.', '2ee1b6a66a909d180cc4924e00c15ad8e906b7c8', 'linkedexisting/README.md'],
  ['Check out a detached worktree at the primary revision.', '0b7cd16c927ae26fb9abeb29ce8367f2747d49dd', 'linkeddetach/README.md'],
  ['Create a branch and populate its worktree in one command.', '4ceda446983706f89db2e667ba1f4e751a5e6a69', 'linkedfull/README.md'],
  ['Check out all 2,349 files from a fresh linked index.', 'ef91bf628b4ef54597e2735c9771b4cb7f2d17c0', 'linkedall/README.md'],
  ['Read every oversized blob in the experiments snapshot.', 'da24667a8411dbed367de9d94bf164fe669864a7', 'wideblob/README.md'],
  ['Create a branch and register its worktree in one command.', '0b3d2e54fb0dfbf18da4dca8e441702ebdd54544', 'linkednew/README.md'],
  ['Create a local branch at HEAD and attach it in a new worktree.', '6c4801b22ab047acb20dc85789a6794ae75925ef', 'newbranch/README.md'],
  ['Register two worktrees and stage and restore a decoder edit.', '0f91f8ce232e436bfffcd07ac7887a1d87c81efe', 'linkedsetup/README.md'],
  ['Attach a free local branch to a new worktree.', '69d0229154a89e75657d18a9b4269a5598aa9593', 'linkedattach/README.md'],
  ['Create an empty detached worktree with checked metadata.', '73dedd7738fc2017a5bbe837c87d2b462519dee8', 'linkedcreate/README.md'],
  ['Rebuild both tree tools from the freshly committed decoder package.', '810e95dd4718d9cab5e8806bbb4438fe88f6d3e2', 'linkedbootstrap/README.md'],
  ['Check out the committed decoder in a fresh linked worktree.', '7bc882347e698ccc9667ece08f632c49fe8d5440', 'linkedrecheckout/README.md'],
  ['Commit a staged decoder edit and keep the next edit in the working file.', '847f7fe208805cd55f91e8ca75b4f47bf0c18ee8', 'linkedcycle/README.md'],
  ['Stage and unstage a decoder edit in a checked linked checkout.', 'da071140819dfe8c1b8b8f231ab87db871bfb829', 'linkededit/README.md'],
  ['Rebuild both tree tools from a checked linked checkout.', '1f658ea2b1de90b50120ee6acc04ee1339121c00', 'linkedrebuild/README.md'],
  ['Select linked checkout paths from checked stage rows.', '02857603b6073447c0b11cc0f2336dffc38c8e4a', 'linkedfiles/README.md'],
  ['Populate working files from a checked linked index.', '369cd9a348dc75be9003b3f30e3094bc0630548a', 'linkedpopulate/README.md'],
  ['Create a missing linked index from history.', '0392ca1e866daa83c6a619be255782be8eddabc1', 'linkedread/README.md'],
  ['Compare the full linked index with a historical tree.', '5e886885dc19f5944c6f032c74544d52858a2b48', 'linkedcached/README.md'],
  ['Compare staged files with linked history.', 'd7dce55c6631e7de23476dd4f31226c4f351af57', 'linkeddiff/README.md'],
  ['Restore a staged file from linked history.', 'b7379feff479b98afe71beccd01a48f9614d3fc9', 'linkedpast/README.md'],
  ['Read historical files in linked worktrees.', '2db92c6617861bd3bca5864ddaeabc170ba1d515', 'linkedhistory/README.md'],
  ['Resolve first-parent revisions in linked worktrees.', '3f4ea836d50aa99507b9370ddc5136e21fcc6a43', 'linkedancestor/README.md'],
  ['Advance an attached branch in a disposable linked checkout.', '5e0e9e877f66f15d746f611a23a564a1a28f45b3', 'linkedadvance/README.md'],
  ['Create a commit from a linked index without moving refs.', '0f5128b5cd9626eddd4d88ac2b71f3009f8aca31', 'linkedcommit/README.md'],
  ['Write the staged tree from a linked worktree.', 'f8ba33288797ffdaa71192ddd7a40f6799abf76e', 'linkedwrite/README.md'],
  ['Unstage a tracked edit in a linked worktree.', 'b2027be00eb417b502c4549f42aeeb1fc1c95a3a', 'linkedrestore/README.md'],
  ['Stage a tracked edit in a linked worktree.', '3f37ed7978dbd7dec2573f7db40e02cd0e975d01', 'linkedadd/README.md'],
  ['Check a tracked file’s status in a linked worktree.', '27ceccda123aee28a670617acd4d7f5e8b4d97e0', 'linkedstatus/README.md'],
  ['Read a committed file from a linked worktree.', 'c8bdd16d12c85603a7f4e2ba6bae36995905064d', 'linkedpath/README.md'],
  ['Resolve a linked worktree’s root tree.', '7616af290e73ccdef7f503c88633b8bb2677e97a', 'linkedtree/README.md'],
  ['Resolve HEAD in a linked worktree.', '84a53b53be4bda884374bbfe89e1b6cd6b4873da', 'linkedhead/README.md'],
  ['Rebuild the tree reader and writer from a linked worktree.', '74030d12bfe5fdc7e35128860340e44d001e2d70', 'linkedbuild/README.md'],
  ['Export a staged package from a linked worktree.', 'a9848b68ac073155a45df8b285bab53e9ad8e74f', 'linkedcheckout/README.md'],
  ['Read staged file contents in a linked worktree.', '185e9e21c868e588b12648a91975e1a42d546ff0', 'linkedshow/README.md'],
  ['List staged files in a linked worktree.', '78befdd6fc122c14e45396bb37531e10674d00e6', 'linkedstage/README.md'],
  ['Read the branch of a linked worktree.', 'd1f3db875617e08f01130fa382280ca97306996d', 'linkedbranch/README.md'],
  ['Print the current branch or stay silent when detached.', '49c44533893447a3f5e4fd3bd153abceaea75edd', 'currentbranch/README.md'],
  ['Report the attached branch in directory status.', '75c9b3230a319c9697ea0c262c5d358704760148', 'branchstatus/README.md'],
  ['Group new directories in default porcelain status.', 'dda640ddc0fd9e2f8e9be0c3ae4a3af6999ae054', 'normalstatus/README.md'],
  ['Report untracked files alongside tracked directory changes.', '1b8479951908b71839539a4ecfdff58b0a4235af', 'allstatus/README.md'],
  ['Stage additions, edits and deletions in one directory.', '713d806d28a77e755345887393b1d87fb5ae0ff8', 'statall/README.md'],
  ['Update a tracked directory in a populated Git index.', 'a763114844eef5747cd646650b03dfbc570223b9', 'statupdate/README.md'],
  ['Stage new files and edits in one Git index update.', '5d4f857ea31e9a3e6150a50c10de878565ce7d85', 'statmixed/README.md'],
  ['Add a new source file to a Git index.', '844dc6ecb025bc0fc1c6a5dafb346dc49581cdd3', 'statinsert/README.md'],
  ['Stage a working edit with its file metadata.', '65034aa7a7b5fe67ed62c923fe0fd95cc582f42c', 'statadd/README.md'],
  ['Replace one staged object ID in a Git index.', 'eab87e4c002a32e7efdb9136a9b5123005ee9fee', 'statreplace/README.md'],
  ['Restore one staged file while preserving sibling records.', '7eb654122aca753514568b2719753b23becb4bdb', 'statfile/README.md'],
  ['Preserve outside index records during directory restores.', '09f026a91c8904ccc4cba50c2a723729ada12c57', 'statdirectory/README.md'],
  ['Keep unchanged file metadata during a staged restore.', '10a22aeff9f974908c5617411ce6254140ee67f6', 'statrestore/README.md'],
  ['Restore the whole index from an earlier commit.', '7571c6cbb5e99e6a74ad2982f582f557adf468d3', 'rootrestore/README.md'],
  ['Restore a staged directory from an earlier commit.', '324fa30218610e9eeffd01f868a18a4240d262b1', 'pastrestore/README.md'],
  ['Unstage a directory while keeping outside edits staged.', '8b1b6a920da3f1652dcb3c99cc437810917b93cd', 'dirrestore/README.md'],
  ['Unstage additions, edits and deletions together.', 'c34fe5ee6a4e22a2a4437a82ec309f3c915b5ab7', 'restoreall/README.md'],
  ['Unstage deletions and edits together.', '50281fdead7468216f6d22ae548d71ff3aca2ecb', 'restoredeleted/README.md'],
  ['Stage tracked edits and deletions in a directory.', '242dabbd166fc3dbc77898864be552e3af66d638', 'trackedupdate/README.md'],
  ['Unstage new files alongside tracked edits.', 'bfe7fd1bd1fa6c4ed292c9bb17dca2d5cba4e435', 'mixedrestore/README.md'],
  ['Stage new files alongside tracked edits.', 'f62c9f8b66132423e333526f4a7cc50d52cbd504', 'mixedadd/README.md'],
  ['Unstage selected edits while keeping working files.', '1b29995dd61d7f49bf4c232d87122182770b9b01', 'multirestore/README.md'],
  ['Stage multiple tracked edits in one update.', 'a27a200272c726ef3262df8aacdc2227a43b07a5', 'multiadd/README.md'],
  ['Rebuild the decoder from the staged directory.', '2654d4ba0b8254063f83a54b94b635711a3e90a2', 'dirbuild/README.md'],
  ['Export staged files from a list of names.', 'd75ea82549f0a0486821492a123da37e3e56a5e5', 'dircheckout/README.md'],
  ['List tracked files in selected directories.', '1c8ec0d236e0628e53de43c7b8764a34be241a24', 'dirfiles/README.md'],
  ['Check status for a whole directory.', '62f2b9d2604756e4a1bbe74fb23fcc309e4b2e6d', 'dirstatus/README.md'],
  ['Report added and removed files in status.', 'd81338c89efd063761f43124c6148c8fc2249dec', 'bigchanges/README.md'],
  ['Report staged and working changes together.', '256fbed96827c4a5b8aaac52f246797ddab577ad', 'bigstatus/README.md'],
  ['Compare a working file with the full index.', '4a9500e69ad0d42147104c4a79c77cfb457d4064', 'bigwork/README.md'],
  ['Advance the branch to the staged child.', '4fa7abe1fb68c749e48c046224be7f0ea36cb5fe', 'bigadvance/README.md'],
  ['Create a child commit from the full index.', '2f896b1e62ded564af9819c8c37100534419b645', 'bigcommit/README.md'],
  ['Check staged objects before writing trees.', '5326e7ce2fd4ecad5d3790fadada926324b694cc', 'presenttree/README.md'],
  ['Write the full experiments tree.', '9e1aed7e152983d27a4c12cc17eefb7e1f2bf99a', 'bigtree/README.md'],
  ['Remove a staged path and keep working edits.', '9747ba0c5990530b60e7846b8429ee9fe50df658', 'bigremove/README.md'],
  ['Add a new source file to the full index.', '6509e04a08de7779479dffcd9ce48af3b577b94f', 'biginsert/README.md'],
  ['Stage a working decoder edit.', '27eff79bd5909b79bc787f1774ca6496d5b5f7b9', 'bigadd/README.md'],
  ['Replace a staged decoder in the full index.', 'ba88acc0ad4e2a050d64f6ef8c178a0a6c9bccb2', 'bigreplace/README.md'],
  ['Review staged experiments changes.', '14d2c4dbfb4c1190bf5fe830a553dadcc13b5475', 'bigcached/README.md'],
  ['List every staged experiments path.', '05ce1f2f0def2e91c42f4afc56c9e241e0ee13c9', 'bigstage/README.md'],
  ['Index the full experiments snapshot.', 'e01ae8b62c5cc5409f81beccc9fef1b6bd208a69', 'bigindex/README.md'],
  ['Compare successive snapshots.', 'd13a747209d19b7313f19686be0442034108d9e5', 'recursivediff/README.md'],
  ['List earlier trees recursively.', '2154dd44cabd8ca9b85c73841a7daae99fd03c9a', 'recursivetree/README.md'],
  ['Rebuild the staged tree decoder.', '85681139c748fa499b67e1d0273e31069a5d17de', 'decoderbuild/README.md'],
  ['Export the whole decoder package.', '5e8fe2928a74ebb5498383cc68b20e371b1184e0', 'largeexport/README.md'],
  ['Export the staged decoder.', '611886d1c0a54130256d5ff947eedb01031c8d9a', 'largecheckout/README.md'],
  ['Stage an earlier version of a file.', '08be73ecf227345c4dff49658293181b53e426e1', 'largerestore/README.md'],
  ['Read earlier versions by path.', '12a8a594c34143e8ba04dae08a499a75b41686d4', 'ancestorpath/README.md'],
  ['Read committed files through HEAD.', '9a043e7791774a81bcfede8f4d8aae2cdb63ea07', 'headpath/README.md'],
  ['Advance a branch from staged edits.', '42cb39429de966941ef557a26ef5deb56eeb4422', 'stagedbranch/README.md'],
  ['Commit the staged decoder package.', 'a130831caa3a084e339ea111d8a236f890321408', 'stagedcommit/README.md'],
  ['Write trees from the staged decoder.', '5a2cd8d856699495acf9ddcd74825e2e1ed2da46', 'largelevel/README.md'],
  ['Stage the full tree decoder package.', 'ecb910fde79dbed0a9b4443e2c6928fe0b491963', 'largeadd/README.md'],
  ['Write an edited tree decoder blob.', 'cc56eee7804bfbe7957255dad50ee91f3c52a079', 'largewrite/README.md'],
  ['Read the full tree decoder source.', '7f16b596e88abbb04377572946a02cb0c20370de', 'largeblob/README.md'],
  ['Read our own source files by path.', '3b4ad461251bedc2704a83ba6eec3df28af5b980', 'treepath/README.md'],
  ['Fix the six test commits in the checker.', 'cf39e2b2df82a5c4e0d4a7eb9f9d22955f67681a', 'fixedroles/README.md'],
  ['Pin each tool to a source commit.', '044c173ce8864475a62e547edd06b44500e947c3', 'rolepin/README.md'],
  ['Check the source package for each role.', 'eb48203856d05db186652f8bd681d9dc29cd10ea', 'rolebuild/README.md'],
  ['Match each executable to its role.', 'fcd6280c3393c5e53212a50749ee4799865b7e83', 'setbuild/README.md'],
  ['Verify the complete set of six tools.', 'f96321d00864a190d7aa38cc38576b32383646a2', 'toolset/README.md'],
  ['Check executable bytes before use.', '94049dc0bb88d585c90fbdcef6c86f7f4d899e45', 'verdictbuild/README.md'],
  ['Rebuild the loose object reader.', 'a3f6f48353db726738879135d1e8111b8af3a93c', 'readerbuild/README.md'],
  ['Rebuild the index snapshot helper.', '49f8de2f5303f08833e8af73c01e6887cd4dd04e', 'snapshotbuild/README.md'],
  ['Rebuild the single-file checkout helper.', '068cd0d71839d444480ad10c45f0719c8edae5d8', 'helperbuild/README.md'],
  ['Rebuild the index encoder too.', '1973a2f9196eb44f0c7fcea08602b41354a5410c', 'encoderbuild/README.md'],
  ['Rebuild both tools twice from Git.', '3acfe665f9afaab5bbaa47492745e92a5cf3b4fd', 'pairbuild/README.md'],
  ['Rebuild checkout and export its sources.', '80df1c47ab20ab707c902aaa711bb96223103cc9', 'exportbuild/README.md'],
  ['Rebuild the installer and its own index.', 'e1a384080ed39408b83e777f36e3b0fc19a316e7', 'installbuild/README.md'],
  ['Rebuild the branch checker from Git.', '39397f0120fb20b76f8808bd5487392c7cb7d44a', 'tipbuild/README.md'],
  ['Check copied files before compilation.', '6155cfd156c98cc2251ac9198f680dbf3e7c84d3', 'buildinputs/README.md'],
  ['Pin both revisions before rebuilding.', '68acf86f9e06a001550336aaef616985c56288dc', 'ancestorbuild/README.md'],
  ['Check files recovered from an ancestor.', '65fc59434f74e365f20d2c78d2365aa2b9d3e32b', 'ancestorreceipt/README.md'],
  ['Recover an index from a first parent.', 'e0abfc740fbcf8f01a019793fc6ae0cf1f77cf02', 'ancestorinstall/README.md'],
  ['Check recovered sources before rebuilding.', 'a1bf5b6cf6877686794ab79da6e35687e2c6ec3a', 'receiptbuild/README.md'],
  ['Check exported files and index together.', 'b213b3e924fd2af6c32a6ec344fe6140b502e054', 'exportreceipt/README.md'],
  ['Verify the installed index byte for byte.', '74a604ad4a22b20bf84192b256219d44aa57dfdb', 'indexreceipt/README.md'],
  ['Check the branch before index installation.', 'be108856b25ae83fd6185c4c8212e5c66f11ce40', 'branchinstall/README.md'],
  ['Install an index from a checked commit.', 'ba5b4775049231e6b011797630644ca931ce6395', 'commitinstall/README.md'],
  ['Check every blob before index installation.', '208f865936189a78fd573fd2a3ced2b5dac3f158', 'sourceinstall/README.md'],
  ['Install a fresh index without overwriting.', 'dd5fef3e029dab1efd9911265288cb86b39edcd4', 'treeinstall/README.md'],
  ['Write index bytes from a checked tree.', 'ae8b269010e57accd2494a78e87d127fb9158a9f', 'treeindexwrite/README.md'],
  ['Check staged paths and IDs against a tree.', 'da34e18404b7631dbc15b933bc000045a0e53551', 'treeindex/README.md'],
  ['Check both revisions for empty directories.', 'edf20122f29137dda9748b69e8a5b18fdc1dcc13', 'treebuild/README.md'],
  ['Reject empty child trees before export.', '57fc6e3cbee1d9ed7c493f57b4de4732a49833f9', 'indexabletree/README.md'],
  ['Check both identities before rebuilding.', '40259d9a6d76aa547e52766d0dee8cac54dbec57', 'identitybuild/README.md'],
  ['Check author and committer fields.', '18d9d09d9ae4a6b5fcf8f2eb7ccc4aa4e203a388', 'commitidentity/README.md'],
  ['Check the child message before rebuilding.', '04fc86a64370ec28e22106303cc2392ef42730b5', 'messagebuild/README.md'],
  ['Compare exact commit message bytes.', '218c3433d6b3fd23d1b0fe3e9d879a093a50bc21', 'commitmessage/README.md'],
  ['Check the parent commit before rebuilding.', 'fc9e1579845f4a2105c85c8fd9563b83bdb52921', 'pinnedbuild/README.md'],
  ['Rebuild the reviewed branch tip.', 'a184e369729980c699fbf8e6c7da1745bea13aa9', 'branchbuild/README.md'],
  ['Check the branch name and its tip together.', '4e388bbc0f643684b8c1973d612070ae97103aeb', 'branchtip/README.md'],
  ['Compare the parent with trusted source files.', '3f4e1fb0a9fef2ef27b0f087e335b957177ccf41', 'baselinebuild/README.md'],
  ['Check both exports before rebuilding.', '1d1902fcc1bfb81d8b2a600d77a75d76f5a8cb28', 'parentbuild/README.md'],
  ['Verify the edited commit has one expected parent.', '829a1b7c4e84fe0c4913834976ad6f1a5899334d', 'parentedit/README.md'],
  ['Verify two exact edits between commits.', '86551268e5ec8379303b4f8f0c26dc17752c87a4', 'commitedit/README.md'],
  ['Check which files changed between two commits.', 'eb176e357e143aa38ef545e6ec6d4646591d5aab', 'commitreview/README.md'],
  ['Check every source file against its commit.', '9ae589cad72880d0b2d467f0f4ae9eb23a6465b9', 'commitsources/README.md'],
  ['Check every source file against its tree.', '155d35143886ff5bb3a82b863d20d2d1f4cdacbc', 'treesources/README.md'],
  ['Match every source file to its loose blob.', '04ad90c7c49d90c31312d680c1d09f0e5a0c19ec', 'manifestguard/README.md'],
  ['Verify both version digits across two exports.', 'fec630287ce6ae328b43bc0b90973bb9442ecd18', 'reviewedit/README.md'],
  ['Verify a single byte change at a chosen offset.', '552a6b3e7cb4845219124ef717c78f70c0877c7d', 'byteedit/README.md'],
  ['Check both exports for unreported changes.', '6a57c76f20d34175a1f523ed49fc5acfe9e592f5', 'reviewpair/README.md'],
  ['Check the change report against file contents.', '24869cf5512cf79022e252cdf53281775cfd48f3', 'manifestdiff/README.md'],
  ['Review and rebuild two checker revisions.', '0cf0cbfd99c60e29d4cf401da3ccc4cdab005370', 'reviewbuild/README.md'],
  ['Check every parent link before comparing files.', '371bfc2ac58b195c57549fe5ed100a8890f1747c', 'chaindiff/README.md'],
  ['Check every commit on the first-parent path.', '1b2dd9f1f3aa6678356139216fd3ed26d3032ce2', 'chaincheck/README.md'],
  ['Compare HEAD with a first-parent ancestor.', '913b5a5bd2d66d631035a088421ca11bc223401f', 'historydiff/README.md'],
  ['Compare files between two commits.', '2c516561bfa092409b1479832a10c083f6ab53b6', 'commitdiff/README.md'],
  ['Compare files across two tree levels.', '0ca22402b5d9dfc16d4c5b8e304eb7e72b71d2f6', 'leveldiff/README.md'],
  ['Verify file listings across two tree levels.', '815fef3e0ed8e0f27efff32d73df911d097d8198', 'twolevel/README.md'],
  ['Check the root and its children together.', '43ca09c4610f7f498d0241fd45d14cbc23dc1fa8', 'rootcheck/README.md'],
  ['Verify all child trees in one batch.', '26a7205b05db67a3d86bb6521e5d019fee62cd55', 'dircheck/README.md'],
  ['Check every immediate directory in order.', '7943c6c00b41209db4cf85c2bab1de716beaf666', 'treedirs/README.md'],
  ['Follow a directory from parent to child.', 'd5b2102356448b5c3139da547315f548e5186f2b', 'treeedge/README.md'],
  ['Check a loose tree against its requested ID.', '257c8daf8079a7b1a4b811549261104a76644250', 'subtreecheck/README.md'],
  ['Check files and directories in Git tree order.', '9b25fbc8d3e9373be286c7a3e055fcdeab22a6ce', 'treesnapshot/README.md'],
  ['Verify a diff against both flat tree bodies.', 'e1a3ce37f9a8f2d6e4f83aa6dfb3be6760851f14', 'flatdiff/README.md'],
  ['Check a flat snapshot against tree bytes.', 'a690af2a8575bcb82027e14b3d41b974998d1621', 'flatsnapshot/README.md'],
  ['Check diff paths and IDs against both trees.', 'eba817014bc91e7ab4a739a3a220e7a5c96b2049', 'diffcheck/README.md'],
  ['Compare two complete committed trees.', 'd7ae15c9f927318e140cc7881474fe17164353c3', 'treediff/README.md'],
  ['Compare a file across two commits.', '28b09d2c2e7b834fd4f4411c876914f9a7b6be70', 'revisiondiff/README.md'],
  ['Rebuild two versions of the checker.', '53d71f597d6f34d854e49501873f34f507e79131', 'revisionbuild/README.md'],
  ['Recover an earlier index from HEAD~N.', '1a4c274b22117fc05263ac7cf749e1295e9e4b30', 'readancestor/README.md'],
  ['Rebuild the checker from committed files.', '332dbb89f8cf3cb1ce4e8301e2b75674c0975a9e', 'headbuild/README.md'],
  ['Reconstruct a fresh index from HEAD.', 'c22fb036b0f7dca692ca0731869f6ed1c7229295', 'readhead/README.md'],
  ['Populate a fresh index from a loose tree.', '9e1700484baa6a30d720027407ce272207ef4522', 'readtree/README.md'],
  ['Rebuild a checker from its staged source files.', '209bcaf1bfee7ec9e125662c467f7a3cfd5b6470', 'stagebuild/README.md'],
  ['Export every staged file into a fresh directory.', '93edf9e107de3f8178fc6c0ce7b00363e47831d2', 'checkoutall/README.md'],
  ['Export a staged file into a fresh directory.', '744d2d4cdca4b2a02983d631ff091d2544052bc4', 'checkoutfile/README.md'],
  ['Restore a staged file from an ancestor without editing the worktree.', 'd9f81df0cfd9774eb3511538b1349f274ee9adbf', 'restorefrom/README.md'],
  ['Read a file from a first-parent ancestor.', 'f8051555c66596538427c6eb0909f6ef0af7fe9c', 'ancestorfile/README.md'],
  ['Find an ancestor up to 31 first-parent steps from HEAD.', 'a70594559e1c3b7b9334704ccf671c3f877221fe', 'ancestor/README.md'],
  ['Follow first parents from HEAD to the root.', '700de995102eda507c2253f662dadcbc6d1549cb', 'firstparent/README.md'],
  ['Unstage one path and keep worktree edits.', 'c10f6a71b5de573e826aff1c184bb8c239f3ae9c', 'unstage/README.md'],
  ['Rebuild a package after staging edits and deletions.', '7d42c335d2acd1414e31d3d11b4f2c3b7b05d228', 'selfstage/README.md'],
  ['Compare staged blobs with captured file bytes.', 'f7fc589134a026ffddf73a62a703d52d1a20e933', 'blobguard/README.md'],
  ['Verify each batch before writing the index.', '46a5b9126d64e33cd28d37704c0e782bef209cd5', 'checkedbatch/README.md'],
  ['Check that staging changes only the requested paths.', 'd30ba0aaa22d753765b8827d309784de40d675c1', 'batchcheck/README.md'],
  ['Stage up to 16 paths in one index update.', '2f961f10357b4647bc8a9c7087608173f70225cf', 'stagebatch/README.md'],
  ['Stage edits and deletions by literal path.', 'f787e31ce6ce7c47bfe05d42382e1d5f966c870e', 'stagepath/README.md'],
  ['Remove one staged file and keep its worktree edits.', '45130bc5408baa952c74ba81d643ff387d5bd90d', 'indexremove/README.md'],
  ['Check status before the first commit.', 'd08c49eda6362d5e122147085ea1bb3bf0590f0c', 'unborn/README.md'],
  ['Report tracked changes across a repository.', 'ad824b8fbe37c4c67adbf0e50cfd1a9eb99b1a22', 'repostatus/README.md'],
  ['Merge paths from a tree and the index.', 'af74e7003624ee662808fc1cd4bd5a445887dc53', 'trackedpaths/README.md'],
  ['List files recursively under a tree.', 'b6758a031ed1cd498ac6becc84306e9322a2865e', 'treefiles/README.md'],
  ['Show staged and unstaged changes for one tracked path.', 'e5574a93f846ef07a86ef988b8c1c873aaeeeff4', 'pathstatus/README.md'],
  ['Compare a worktree file with its staged bytes.', '7c957437c40b767b4d5eb0ec7b0dd6c923ea2e48', 'workdiff/README.md'],
  ['Compare a staged file with HEAD.', '6c077e8a708d91b098585addf6bd16733509eaab', 'stagediff/README.md'],
  ['Read a staged file after editing or deleting it.', 'ef0fcbf9fd138f7c185e3178bc4eccac666c1e18', 'indexlookup/README.md'],
  ['Rebuild a checked package from its own repository history.', 'b064dc61726c1648e9ce3a800e5ccef3b53dd7db', 'rebuild/README.md'],
  ['Initialize a private repository with an unborn branch.', '8200a7aa6fd676f3c2383128817768f21ca0ac9b', 'initrepo/README.md'],
  ['Advance a branch and recover staged source through HEAD.', 'a979c7dd5484087f04dc845426867709cef698cf', 'advance/README.md'],
  ['Update a loose branch only when its old value matches.', '0115ef6babd59c4fa74c2354db2777b9ff9bfdca', 'refupdate/README.md'],
  ['Commit and recover the verifier’s own source files.', 'c57a7b591f404e3baa604396c92cf10a882e63d9', 'selfsnapshot/README.md'],
  ['Create a commit with one message and up to two parents.', '2609b4e778516c45925a32ff2d3a116fb7ad0b77', 'makecommit/README.md'],
  ['Write nested trees from staged regular files.', '7e156917dd18203f355655bb4494bbd6754584c7', 'nestedtree/README.md'],
  ['Group staged paths by their first directory.', '04f77d0f139285a14dee5a3349ab072755381065', 'treegroup/README.md'],
  ['Write a flat tree from staged regular files.', '4b88f407da7ac85bfdba43c1e263cf4d5b46b920', 'flattree/README.md'],
  ['Stage one regular file from a literal worktree path.', '98d1b7a9f78766d7fb5d19b233ff8350efacb5af', 'addfile/README.md'],
  ['Stage one object ID while preserving other staged paths.', 'ce937b05eef27d8f7aaadab8f7244409e67ab154', 'indexupdate/README.md'],
  ['Recover staged IDs and paths for rewriting the index.', '43b2d40dbf5e4df5a78c58ba71a7b4792d5559ce', 'indexsnapshot/README.md'],
  ['Check for stale index bytes before replacing a snapshot under lock.', 'fa25db128db6ab6f44c35bf69e26ba8593f93b8d', 'indexinstall/README.md'],
  ['Serialize a complete version 2 index with a supplied checksum.', '851be9746a38fa72f929de98545b3cfceeca2bf3', 'indexwrite/README.md'],
  ['Reject file and directory conflicts anywhere in the index.', '2b0330c2bd056a49ffcfaed58c2b4a6ce590edac', 'indexpaths/README.md'],
  ['Write up to 128 index entries in strict path order.', '42292cb59d26c432317ca54fe6c76918b15a6f17', 'indexsequence/README.md'],
  ['Read back a written index entry and preserve every byte after it.', '26d060bd46cb415acbebc636a6eaa66bb31ab64d', 'indexround/README.md'],
  ['Encode a regular file entry for a version 2 index.', '2cdc36af69899c90e173df3717d874cd5f537d8a', 'indexencode/README.md'],
  ['Print the mode, object ID and stage beside each path.', 'fdedcddae11660f775d3e2ead1db6b25a626530f', 'liststage/README.md'],
  ['List staged paths in order with NUL separators.', '18f639d741d8c404f7183fb398a7bb180fb5d0bb', 'listfiles/README.md'],
  ['Check index extension lengths and compare the stored checksum.', '1a223035515e5431ce17175ee6729521922d6b31', 'indexfile/README.md'],
  ['Check the declared index entries in raw path order.', 'a2c4bd2862f6e4e684b4f5e0cf362970a2d9902e', 'indexrecords/README.md'],
  ['Read one staged file’s ID and path, preserving the next record.', 'de0371369d56b7e7dc9404a64d4020d1750109b6', 'indexentry/README.md'],
  ['Read and write the entry count in a version 2 index header.', '4e685f1b66735af8b35237f1894960f290bf4469', 'indexheader/README.md'],
  ['List tree entries in order with raw names and NUL separators.', '9ddcee933768b77e26c355d27916ee5bc396215d', 'listtree/README.md'],
  ['Convert object IDs between raw bytes and lowercase hex.', '4846ad41d2ceedadc48a1ddd7e61635e57126070', 'oidcodec/README.md'],
  ['Check the path in HEAD:file before reading committed bytes.', '10dbf5c423031bf7c697aaca0bbf7596462e8dcb', 'headfile/README.md'],
  ['Distinguish a branch from a detached commit in HEAD.', '93c7d667272841f7169b5ffa1fa8868d307403cc', 'headref/README.md'],
  ['Read a commit ID from a loose branch file.', '5f94ada199861301b4ad009f902b8145fcceb024', 'directref/README.md'],
  ['Check each path component before reading a file at a commit.', 'f1fb9feadda217c9cc667333ed16c143e9742a5c', 'showfile/README.md'],
  ['Find a file or folder by its exact name.', 'ea04fc57794a8636ed503ac923c31687696a83a8', 'treelink/README.md'],
  ['Follow a commit to its tree or either parent.', '7c09f61157a4da5a166c79f576b205e9a226f77b', 'commitlink/README.md'],
  ['Check commit bytes before storing a loose commit.', '39301f55f05ff6eef642902ed63fad0c4a28dfdc', 'commitwrite/README.md'],
  ['Check tree entries before storing a loose tree.', 'ba8fe70484fe9d379e0402dcc09b3846f7f9e05c', 'treewrite/README.md'],
  ['Check every byte before reusing a loose blob.', '82d04a7200bc88522c3a407a1909c5b33edb78d8', 'loosewrite/README.md'],
  ['Check a loose object against its requested ID.', 'a1ca4bf3dd9e7e16e1ed5840d0f4b04063547270', 'looseread/README.md'],
  ['Map full object IDs to loose paths and back.', 'c567b51e4b58aff57f72439a2115e82e272b3945', 'loosepath/README.md'],
  ['Read the type and recover every payload byte.', 'b56e6baf8a0196aa6c2efc9dc2b48594a2dc3212', 'unframe/README.md'],
  ['Frame blobs, trees and commits with byte counts.', 'edebaf9e84e030f0c5115bed7a9daeeea63f5d49', 'frames/README.md'],
  ['Read commits with parent order and message intact.', '0064b8741460dcb4610e177581d6c79413dac5e1', 'commit-codec/README.md'],
  ['Recover every folder entry exactly.', trees, 'tree-codec/README.md'],
  ['Check order and catch duplicate names.', 'd54cefdd0f52217589196500222dace581503546', 'ordering/README.md'],
  ['Write commits with 0–2 parents.', first, 'commits.log'],
  ['Write Git folder listings.', first, 'tree-body.log'],
  ['Read files back byte for byte.', first, 'decode.log'],
  ['Write files with the right byte count.', first, 'checked.log'],
];
const entries = log.map(([text, rev, path]) => {
  assert.match(text, /^[^<>&]+$/);
  assert.match(rev, /^[a-f0-9]{40}$/);
  assert.match(path, /^(?:[\w-]+\/)*[\w-]+\.(?:log|md)$/);
  return `<li><a href="${file(rev, 'evidence/' + path)}">${text}</a></li>`;
});
assert(log.length > 0);
assert.equal(new Set(log.map(([, rev, path]) => rev + path)).size, log.length);
const intro = 'We’re proving that our code preserves every byte when it writes and reads Git data, so you get back exactly what you saved.';
cpSync('assets', 'public', { recursive: true });
writeFileSync('public/index.html', `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Git Verified — Independent progress log</title>
<meta name="description" content="${intro}">
<link rel="canonical" href="https://gitverified.dev/">
<meta property="og:title" content="Git Verified">
<meta property="og:type" content="website">
<meta property="og:description" content="${intro}">
<meta property="og:url" content="https://gitverified.dev/">
<meta property="og:image" content="https://gitverified.dev/share.png">
<meta property="og:image:alt" content="Git Verified — Independent progress log">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/mark.svg">
<link rel="stylesheet" href="/style.css">
<script defer src="/_vercel/insights/script.js"></script>
</head>
<body>
<main>
<header><h1>Git Verified</h1>Independent progress log</header>
<p class="intro">${intro}</p>
<h2>Proved so far</h2>
<ol>
${entries.join('\n')}
</ol>
<p>A file <code>a</code> and a folder <code>a/</code> share a name. Checking only neighbors misses that when <a href="${file('d54cefdd0f52217589196500222dace581503546','evidence/ordering/witness.log')}"><code>a.c</code> sorts between them</a>.</p>
<p>We read loose blobs up to 9,999,999 bytes and write them up to 99,999 bytes. We read and write tree bodies up to 9,999 bytes. We create fresh version 2 indexes up to 1 MiB in batches of 128 entries. In a private repository without reflogs, we can create a local branch at attached HEAD and populate its linked worktree in one command. We can also populate a detached worktree at the same revision or check out an available local branch at a different revision. We can register a locked worktree on a new branch without populating it. We can list attached and detached worktrees in a stable sibling layout and lock a sibling with or without a reason, then unlock it. We can print the current branch before the first commit and after it, including in a linked worktree with a known layout. We can resolve attached and detached HEAD there using loose refs and read committed files through the shared root tree. We can compare one tracked file with its linked index and HEAD, then stage or unstage an edit and write the linked index as a tree. We can create a child commit from it and conditionally advance the attached branch in a private checkout without reflogs. We can list, read and check out every regular file in a fresh linked worktree independently of the primary index. We can rebuild both tree tools from a checked checkout of the decoder package. We can show the attached branch without an upstream, report staged and working changes in selected directories and list individual untracked files or group new directories when no ignore rules apply, list their staged names and object IDs, export up to 128 named files into a fresh directory, compare them with an earlier tree and stage or unstage up to 128 new or edited files together in a synthetic index. We can stage additions, edits and deletions in a Git version 2 index under one literal directory with up to 128 files and no ignore rules. We can unstage added, deleted and edited paths together by name or by directory while preserving working changes. We can also restore a staged directory or the entire index from an earlier first-parent commit. File, directory and whole-index restores can retain unchanged file metadata from Git version 2 indexes. We can stage up to 128 new and tracked files together or replace one tracked object ID while retaining every other index record. We can write trees with up to 256 entries per directory and check for missing loose objects. We can create a child commit from that index and conditionally advance an attached loose branch in a private repository. The proofs assume our rules and tools are correct. We also <a href="${file(latest,'evidence/linkedrebuild/checked.log')}">test against Git</a>.</p>
<p>Loose object reads and writes trust the filesystem, zlib and hashing. Git itself remains unverified.</p>
<footer>
<a href="${source}/tree/verified-git/experiments/blob">Source</a> · <a href="${file(latest,'README.md')}">Scope</a> · <a href="${source}/commits/verified-git/experiments/blob">History</a>
<div>Made with &lt;3 in SF by <a href="https://nuanced.dev/">nuanced.dev</a></div>
</footer>
</main>
</body>
</html>\n`);
