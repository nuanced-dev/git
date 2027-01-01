// Run from experiments/site in a full checkout after generating public/index.html.
import { readFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import assert from 'node:assert/strict';

const git = (...args) => execFileSync('git', args, { encoding: 'utf8', maxBuffer: 32 * 1024 * 1024 }).trim();
const tip = git('rev-parse', process.argv[2] || 'verified-git');
const history = new Set(git('rev-list', tip).split('\n'));
const html = readFileSync('public/index.html', 'utf8');
const sections = [...html.matchAll(/<details id="([^"]+)" data-state="([^"]+)">([\s\S]*?)<\/details>/g)];
assert(html.includes('<h2>Milestones</h2>'));
assert(sections.length > 0 && sections.length <= 10);
const complete = sections.filter(([, , state]) => state === 'Complete').length;
assert(html.includes(`<span>${complete} of ${sections.length} complete</span>`));
const anchors = [...html.matchAll(/ id="([^"]+)"/g)].map(m => m[1]);
assert.equal(anchors.length, new Set(anchors).size);
for (const id of 'storage stage index commit files status branch worktree rebuild'.split(' ')) assert(anchors.includes(id), id);
const rows = new Set();
for (const [, key, state, section] of sections) {
  assert(['Complete','Started','Now','Planned'].includes(state), key);
  assert(section.includes(`<small>${state}</small>`));
  assert.match(section, /class="criterion">.+<\/div>/);
  const list = html.match(new RegExp(`<ul data-topic="${key}"[^>]*>([\\s\\S]*?)</ul>`));
  const ids = [...(list?.[1] || '').matchAll(/<li id="([^"]+)">/g)];
  assert.equal(ids.length === 0, state === 'Planned');
  assert.equal(section.includes(`href="#evidence-${key}"`), ids.length > 0);
  assert(!section.includes('<li'));
  console.log(key, state, ids.length);
  for (const [, id] of ids) {
    assert(!rows.has(id), id);
    rows.add(id);
  }
}
assert.equal(sections.filter(([, , state]) => state === 'Now').length, 1);
assert(html.includes('/mark.svg?v=5a5ad9'));
assert(html.includes('/favicon.ico?v=5a5ad9'));
assert.equal(rows.size, [...html.matchAll(/<li /g)].length);
assert(html.includes(`data-checks="${rows.size}"`));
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
