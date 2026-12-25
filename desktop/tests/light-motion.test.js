'use strict';
// The window must not take the brain's processor. Measured in the real app (Electron, no
// graphics card): the orb's shape-changing animation cost 28% of one core with nothing
// happening, and the "breathing" message box 40% more while Claw worked (docs/SPEED.md).

const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const dir = path.join(__dirname, '..', 'src', 'renderer');
const read = (f) => fs.readFileSync(path.join(dir, f), 'utf8');

test('weaker computers get light motion, in both windows', () => {
  for (const f of ['app.js', 'quickbar.js']) assert.match(read(f), /hardwareConcurrency \|\| 8\) <= 4\) document\.documentElement\.dataset\.lightMotion = 'true'/);
  const tokens = read('tokens.css');
  assert.match(tokens, /html\[data-light-motion="true"\] \.orb > i \{ animation-name: orb-spin; animation-timing-function: steps\(48\); \}/);
});

test('the message box does not animate its border while Claw works', () => {
  const css = read('styles.css');
  assert.doesNotMatch(css, /body\[data-working="true"\] \.reply, body\[data-working="true"\] \.composer \{ animation: breathe/);
});
