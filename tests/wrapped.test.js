import test from 'node:test';
import assert from 'node:assert/strict';
import { compareGuess, buildWrappedAward, buildDailyHeatmap, formatGuessInput } from '../docs/wrapped.js';
import { loadWrappedGuess, saveWrappedGuess, clearState, WRAPPED_GUESS_KEY } from '../docs/storage.js';

const row = (date, type, category, amount_cents, id) => ({
  date, type, category, amount_cents, id, description: id,
});

test('Wrapped exact comparison handles signed cents and rejects non-exact inputs', () => {
  assert.deepEqual(compareGuess(10000, 10255), {
    differenceCents: '255', absoluteDifference: '$2.55', direction: 'under',
  });
  assert.equal(compareGuess(10000, 9745).direction, 'over');
  assert.equal(compareGuess(10000, 9745).absoluteDifference, '$2.55');
  assert.equal(compareGuess(10000, 10000).direction, 'matched');
  assert.equal(formatGuessInput(-10005), '-100.05');
  assert.throws(() => compareGuess(1.5, 2), /integer cents/);
});

test('Wrapped award ranks classified expense and refund rows with stable tie order', () => {
  const summary = { expenseRows: [
    row('2026-05-01', 'expense', 'Zeta', -100, 'z1'),
    row('2026-05-02', 'refund', 'Alpha', 20, 'a1'),
    row('2026-05-03', 'expense', 'Alpha', -30, 'a2'),
    row('2026-05-04', 'transfer', 'Alpha', -1000, 'transfer'),
  ] };
  const award = buildWrappedAward(summary);
  assert.equal(award.category, 'Alpha');
  assert.equal(award.count, 2);
  assert.deepEqual(award.rows.map(item => item.id), ['a1', 'a2']);
  assert.equal(buildWrappedAward({ expenseRows: [] }), null);
});

test('Wrapped calendar heatmap keeps empty dates distinct from zero and includes refund days', () => {
  const heatmap = buildDailyHeatmap({ month: '2024-02', expenseRows: [
    row('2024-02-01', 'expense', 'Food', -105, 'e1'),
    row('2024-02-29', 'refund', 'Food', 205, 'r1'),
    row('2024-02-02', 'transfer', 'Transfer', -500, 't1'),
  ] });
  assert.equal(heatmap.length, 29);
  assert.equal(heatmap[0].valueCents, 105);
  assert.equal(heatmap[1].valueCents, null);
  assert.equal(heatmap[28].valueCents, -205);
  assert.equal(heatmap[28].count, 1);
});

test('Wrapped guesses persist per month locally and clear with Compass data', () => {
  const values = new Map();
  const storage = { getItem: key => values.get(key) ?? null, setItem: (key, value) => values.set(key, value), removeItem: key => values.delete(key) };
  assert.equal(loadWrappedGuess(storage, '2026-05'), null);
  saveWrappedGuess(storage, '2026-05', 25075);
  assert.equal(loadWrappedGuess(storage, '2026-05'), 25075);
  assert.equal(loadWrappedGuess(storage, '2026-06'), null);
  assert.throws(() => saveWrappedGuess(storage, '2026-05', 1.25));
  clearState(storage);
  assert.equal(values.has(WRAPPED_GUESS_KEY), false);
});
