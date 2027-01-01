// Vercel only sees experiments/site. Extract the table in a full checkout.
import { execFileSync } from 'node:child_process';
import { writeFileSync } from 'node:fs';
import assert from 'node:assert/strict';

export function commands() {
  const pin = 'dec13ab65fd1479d0d70a320aeac692fd289dcf2';
  const source = execFileSync('git', ['show', pin + ':git.c'], {encoding: 'utf8'});
  const table = source.split('static struct cmd_struct commands[] = {')[1].split('};')[0];
  const names = [...table.matchAll(/\{\s*"([^"]+)",\s*cmd_\w+/g)].map(match => match[1]);
  assert.equal(names.length, 149);
  assert.equal(new Set(names).size, names.length);
  return {pin, names};
}

if (process.argv.includes('--write')) {
  writeFileSync('commands.json', JSON.stringify(commands(), null, 2) + '\n');
}
