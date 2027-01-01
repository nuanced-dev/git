import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const {pin, names} = JSON.parse(readFileSync('commands.json', 'utf8'));

// One public demonstration per highlighted operation. Never infer aliases,
// count Git's own reference runs or promote an operation to a whole command.
const examples = new Map([
  ['add', 'linkedpairadd'],
  ['branch', 'newbranch'],
  ['cat-file', 'wideblob'],
  ['checkout-index', 'checkoutfile'],
  ['commit', 'fullcycle'],
  ['commit-tree', 'linkedpaircommit'],
  ['diff', 'linkedrefdiff'],
  ['diff-tree', 'recursivediff'],
  ['hash-object', 'largewrite'], // -w --stdin
  ['ls-files', 'linkedfiles'],
  ['ls-tree', 'listtree'],
  ['read-tree', 'linkedrefread'],
  ['restore', 'linkedpairrestore'],
  ['rev-parse', 'linkedref'],
  ['show', 'linkedrefshow'],
  ['status', 'linkedallstatus'],
  ['update-index', 'bigreplace'],
  ['update-ref', 'refupdate'],
  ['worktree', 'worktreelock'],
  ['write-tree', 'linkededittree'],
]);

export function commandMap(checks) {
  assert.equal(names.length, 149);
  for (const [name, check] of examples) {
    assert(names.includes(name), name);
    assert(checks.has(check), check);
  }
  const cells = names.map(name => {
    const check = examples.get(name);
    return `<span title="git ${name}"${check ? ` data-check="${check}"` : ''}></span>`;
  });
  return `<figure id="map">
<div class="commands" role="img" aria-label="Git built-ins in git.c order, including aliases and helpers. Published examples for ${[...examples.keys()].join(', ')}. The cross is a spacer.">
${cells.join('\n')}
<span aria-hidden="true"></span>
</div>
<figcaption>Each square is a Git built-in name at ${pin.slice(0, 10)}. Purple marks ${examples.size} of ${names.length} with a published Rattle example. No command is fully verified.</figcaption>
</figure>`;
}
