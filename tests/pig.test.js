import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { PIG_MESSAGES, PIG_STATES, transitionPigState } from '../docs/pig.js';

test('pig follows the chat lifecycle and treats partial coverage supportively', () => {
  let state = 'idle';
  state = transitionPigState(state, 'focus');
  assert.equal(state, 'listening');
  state = transitionPigState(state, 'submit');
  assert.equal(state, 'thinking');
  state = transitionPigState(state, 'success');
  assert.equal(state, 'reveal');
  state = transitionPigState(state, 'partial');
  assert.equal(state, 'supportive');
  assert.match(PIG_MESSAGES.supportive, /coverage and exclusions/i);
});

test('pig supports safe errors, resets, and rejects invalid state transitions', () => {
  assert.deepEqual(PIG_STATES, ['idle', 'listening', 'thinking', 'reveal', 'supportive']);
  assert.equal(transitionPigState('thinking', 'failure'), 'supportive');
  assert.equal(transitionPigState('supportive', 'reset'), 'idle');
  assert.throws(() => transitionPigState('sleeping', 'submit'), /Unknown pig state/);
  assert.throws(() => transitionPigState('idle', 'success'), /not allowed/);
});

test('chat markup exposes the companion accessibly and styles all states', async () => {
  const html = await readFile(new URL('../docs/index.html', import.meta.url), 'utf8');
  const js = await readFile(new URL('../docs/app.js', import.meta.url), 'utf8');
  const css = await readFile(new URL('../docs/styles.css', import.meta.url), 'utf8');
  assert.match(html, /id="pig-companion" class="pig-companion" data-state="idle"/);
  assert.match(html, /id="pig-message"[^>]*role="status" aria-live="polite"/);
  assert.match(html, /radialGradient id="pig-glaze"/);
  assert.match(html, /id="pig-description"/);
  assert.match(html, /class="pig-fallback"/);
  assert.match(js, /transitionPigState/);
  assert.match(js, /dataset\.visual = visualReady \? 'ceramic' : 'fallback'/);
  assert.match(js, /decorative companion must never prevent the deterministic chat path/);
  for (const state of PIG_STATES) assert.match(css, new RegExp(`#pig-companion\\[data-state="${state}"\\]`));
  assert.match(css, /fill:url\(#pig-glaze\)/);
  assert.match(css, /filter:drop-shadow/);
  assert.match(css, /data-visual="fallback"/);
  assert.match(css, /prefers-reduced-motion:\s*reduce/);
  assert.doesNotMatch(js, /eval\s*\(/);
});

test('release smoke rehearses desktop, mobile, reduced-motion, and mascot fallback paths', async () => {
  const smoke = await readFile(new URL('../scripts/release_smoke.py', import.meta.url), 'utf8');
  assert.match(smoke, /viewport\": \{\"width\": 1280/);
  assert.match(smoke, /viewport=\{\"width\": 390, \"height\": 844\}/);
  assert.match(smoke, /reduced_motion.*reduce/);
  assert.match(smoke, /data-visual='ceramic'/);
  assert.match(smoke, /data-visual='fallback'/);
  assert.match(smoke, /fallback_keeps_chat_available/);
});
