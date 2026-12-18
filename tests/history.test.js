// Ticket 23 - CMP-1128-D2-03: the surplus bars start at $0, point the right way and show missing months.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { historyColumns } from '../docs/history.js';

const row = (month, amount_cents) => ({ date: `${month}-05`, amount_cents, description: 'x', account: 'Checking',
  predicted_type: amount_cents < 0 ? 'expense' : 'income', predicted_category: 'x' });

test('a shortfall goes down from the $0 line, a surplus goes up, with one scale for both', () => {
  const { plotHeight, zeroTop, columns } = historyColumns([row('2026-01', 10000), row('2026-02', -5000)]);
  assert.equal(zeroTop, plotHeight * 2 / 3);
  assert.deepEqual(columns.map(c => c.cents), [10000, -5000]);
  assert.equal(columns[0].barTop, 0);
  assert.equal(columns[1].barTop, zeroTop);
  assert.equal(columns[0].barHeight, 2 * columns[1].barHeight);
});

test('a $0 month has no bar, and only $0 months do not divide by zero', () => {
  const { plotHeight, zeroTop, columns } = historyColumns([row('2026-01', 500), row('2026-01', -500)]);
  assert.equal(columns[0].barHeight, 0);
  assert.equal(zeroTop, plotHeight);
});

test('months without data are one gap with their number, across a year end', () => {
  const { columns } = historyColumns([row('2025-11', 100), row('2026-02', 100), row('2026-03', 100)]);
  assert.deepEqual(columns.map(c => c.missing ?? c.month), ['2025-11', 2, '2026-02', '2026-03']);
});

test('all months in shortfall hang from a $0 line at the top', () => {
  const { plotHeight, zeroTop, columns } = historyColumns([row('2026-01', -100)]);
  assert.equal(zeroTop, 0);
  assert.equal(columns[0].barHeight, plotHeight);
});
