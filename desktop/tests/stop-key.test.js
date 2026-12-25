'use strict';
// Visible hands: one function key takes control back while Claw works, and only then.
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const main = fs.readFileSync(path.join(__dirname, '..', 'src', 'main.js'), 'utf8');
const app = fs.readFileSync(path.join(__dirname, '..', 'src', 'renderer', 'app.js'), 'utf8');

test('the stop key is registered only while a task runs, and stops it', () => {
  assert.match(main, /const want = status && status\.taskId \? String\(\(desktop && desktop\.stop_key\) \|\| 'F9'\) : null;/);
  assert.match(main, /if \(stopKeyOn\) globalShortcut\.unregister\(stopKeyOn\);/);
  assert.match(main, /await stopCurrent\(\);\n    notify\('You have control again'/);
  assert.match(main, /onChange: \(status\) => \{\n      syncStopKey\(status\);/);
});

test('the window says which key takes control back', () => {
  assert.match(app, /to take back control\./);
});
