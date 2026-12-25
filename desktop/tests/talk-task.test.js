'use strict';
// The Talk / Task switch. Talk is a conversation only; Task lets Claw act. Both message boxes
// (the first one and the reply box) carry the switch, and every message says which mode it is in,
// so the backend never has to guess.

const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const dir = path.join(__dirname, '..', 'src', 'renderer');
const html = fs.readFileSync(path.join(dir, 'index.html'), 'utf8');
const js = fs.readFileSync(path.join(dir, 'app.js'), 'utf8');

test('both message boxes have a Talk and a Task button', () => {
  const groups = html.match(/class="mode-switch[^"]*"/g) || [];
  assert.strictEqual(groups.length, 2);
  assert.strictEqual((html.match(/data-mode="talk"/g) || []).length, 2);
  assert.strictEqual((html.match(/data-mode="task"/g) || []).length, 2);
  assert.ok(html.includes('id="i-talk"') && html.includes('id="i-task"'));
});

test('every message to the backend says its mode', () => {
  assert.match(js, /'\/tasks\/run', threadId \? \{ task, thread_id: threadId, mode \} : \{ task, mode \}/);
});

test('the choice is remembered, and Task is the default', () => {
  assert.match(js, /localStorage\.setItem\('claw\.mode'/);
  assert.match(js, /saved = 'task'/);
});

test('a Talk reply is shown while it is written, and kept out of the audit list', () => {
  assert.match(js, /e\.kind === 'reply_partial'/);
  assert.match(js, /filter\(\(e\) => e\.kind !== 'reply_partial'\)/);
});
