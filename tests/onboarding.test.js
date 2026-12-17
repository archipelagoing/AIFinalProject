import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';

const html = await readFile(new URL('../docs/index.html', import.meta.url), 'utf8');
const js = await readFile(new URL('../docs/app.js', import.meta.url), 'utf8');
const css = await readFile(new URL('../docs/styles.css', import.meta.url), 'utf8');

test('first-run onboarding explains the local three-step path and has helpful empty states', () => {
  assert.match(html, /id="onboarding-title"/);
  assert.match(html, /class="onboarding-steps"/);
  assert.match(html, /Nothing is uploaded/);
  assert.match(html, /id="wrapped-empty"/);
  assert.match(html, /No totals or story progress are invented/);
});

test('fictional demo loading is parallel, visible, local, and recoverable', () => {
  assert.match(js, /Promise\.all\(names\.map/);
  assert.match(html, /id="demo-progress"/);
  assert.match(js, /\$\('#demo-progress'\)/);
  assert.match(js, /aria-valuetext/);
  assert.match(js, /aria-busy/);
  assert.match(js, /Demo files could not be loaded/);
  assert.match(js, /importCSV\(next, text, name\)/);
  assert.match(js, /window\.addEventListener\('hashchange'/);
});

test('onboarding remains responsive without adding motion or external assets', () => {
  assert.match(css, /\.onboarding-steps\{display:grid;grid-template-columns:repeat\(3,1fr\)/);
  assert.match(css, /@media\(max-width:600px\)\{\.onboarding\{/);
  assert.match(css, /\.empty-actions>\*\{width:100%/);
  assert.match(css, /prefers-reduced-motion/);
  assert.match(html, /connect-src 'self'/);
});
