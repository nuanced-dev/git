// Run from experiments/site in a full checkout after generating public/index.html.
import { readFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import assert from 'node:assert/strict';

const git = (...args) => execFileSync('git', args, { encoding: 'utf8', maxBuffer: 32 * 1024 * 1024 }).trim();
const tip = git('rev-parse', process.argv[2] || 'verified-git');
const history = new Set(git('rev-list', tip).split('\n'));
const html = readFileSync('public/index.html', 'utf8');
const sections = html.match(/<details id="[^"]+">[\s\S]*?<\/details>/g);
assert(sections.length <= 10);
const rows = new Set();
for (const section of sections) {
  const ids = [...section.matchAll(/<li id="([^"]+)">/g)];
  assert.equal(ids.length, Number(section.match(/(\d+) checks/)[1]));
  for (const [, id] of ids) {
    assert(!rows.has(id), id);
    rows.add(id);
  }
}
assert(html.includes(rows.size + ' checks across ' + sections.length + ' milestones'));
const paths = [];
for (const [, row] of html.matchAll(/<li id="[^"]+">([\s\S]*?)<\/li>/g)) {
  const links = [...row.matchAll(/href="https:\/\/github\.com\/nuanced-dev\/git\/blob\/([0-9a-f]{40})\/(experiments\/blob\/[^"]+)"/g)];
  assert.equal(links.length, 2);
  assert.equal(links[0][1], links[1][1]);
  assert(links[0][2].endsWith('/src/lib.rt'));
  assert(links[1][2].startsWith('experiments/blob/evidence/'));
  for (const [, rev, path] of links) {
    assert(history.has(rev), rev);
    paths.push(rev + ':' + path);
  }
}
assert.equal(new Set(paths).size, rows.size * 2);
const aside = html.match(/<aside>([\s\S]*?)<\/aside>/)[1];
const extra = [...aside.matchAll(/href="https:\/\/github\.com\/nuanced-dev\/git\/blob\/([0-9a-f]{40})\/(experiments\/blob\/[^"]+)"/g)];
assert.equal(extra.length, 3);
for (const [, rev, path] of extra) {
  assert(history.has(rev), rev);
  paths.push(rev + ':' + path);
}
const objects = execFileSync('git', ['cat-file', '--batch-check'], {
  input: paths.join('\n') + '\n', encoding: 'utf8',
}).trim().split('\n');
objects.forEach((result, i) => assert.match(result, /^[a-f0-9]{40} blob [1-9]\d*$/, paths[i]));
console.log(rows.size, 'checks,', sections.length, 'milestones,', paths.length, 'GitHub file links verified against', tip);
