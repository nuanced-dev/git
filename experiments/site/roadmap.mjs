// A completed outcome needs a named demonstration in its own check list.
// State changes require review. Adding checks never advances an outcome.
export const roadmap = [
  {
    id: 'storage', title: 'Save and read Git objects', state: 'Complete',
    goal: 'Save a README, then read it back. Our tools preserve every byte of files, folder listings and commits stored as loose SHA-1 objects. Packed objects come later.',
    proof: ['decode.log', 'tree-codec', 'commit-codec'],
  },
  {
    id: 'stage', title: 'Stage and unstage edits', state: 'Complete', includes: ['index'],
    goal: 'Staged too much? We unstaged a README edit, a deletion and two new files. Five other files stayed staged. Our results matched Git’s, and nothing changed on disk in the working folder. This covers regular files without conflicts.',
    proof: ['linkedpairadd', 'linkedpairrestore'],
  },
  {
    id: 'commit', title: 'Commit the staged version', state: 'Complete',
    goal: 'Fix a typo after git add. The commit leaves that fix out, just as Git does. With the same author, time and message, our two-file test produced the same commit ID.',
    proof: ['linkededitcommit'],
  },
  {
    id: 'files', title: 'Recover committed files', state: 'Complete',
    goal: 'Check out that commit in another folder. Both files match the saved versions, and the newer drafts stay put. Git still sets up the second worktree.',
    proof: ['linkededitcheckout'],
  },
  {
    id: 'status', title: 'Show what changed', state: 'Now',
    goal: 'What’s saved, and what’s staged? We matched Git on all 5,018 entries in a test snapshot of our project and its staging index. These listings skip file contents. Full-checkout status, symlinks and ignore rules remain open.',
  },
  {
    id: 'branch', title: 'Work across branches', state: 'Started', includes: ['worktree'],
    goal: 'Make a fix on a review branch while keeping main open. We can advance the branch in a linked worktree. Merging conflicting edits is still ahead.',
  },
  {
    id: 'rebuild', title: 'Build Git Verified with itself', state: 'Started',
    goal: 'Check out our source and rebuild the tools that read and write Git trees. That works today, but Git still sets up the repository. We want to run the whole cycle ourselves.',
  },
  {
    id: 'packs', title: 'Read packed repositories', state: 'Planned',
    goal: 'After git gc, one version of a file may be stored as changes to another. We need to reconstruct it from the pack before we can read that history.',
  },
  {
    id: 'network', title: 'Clone, fetch and push', state: 'Planned',
    goal: 'Push a fix, then fetch it on another machine. We need to exchange objects with a Git server and agree on which commit the branch points to.',
  },
  {
    id: 'tools', title: 'Run everyday tools unchanged', state: 'Planned',
    goal: 'Open an editor’s Source Control tab. To stand in for Git, we need to match the output, exit codes and file changes its commands expect.',
  },
];
