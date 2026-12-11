// Run from the repository root: node --test docs/tests/
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import {
  emptyState, importCSV, monthTotals, compareMonths, pctChange, buildXRay, reconcileXRay, calculateScenario, months
} from '../engine.js';

const read = name => readFileSync(new URL(name, import.meta.url), 'utf8');
const expected = JSON.parse(read('./expected-totals.json'));
const DEMO = ['synthetic_checking_2026_Jan-Jun.csv', 'synthetic_savings_2026_Jan-Jun.csv'];

async function loadDemo() {
  let state = emptyState();
  for (const name of DEMO) state = (await importCSV(state, read(`../demo/${name}`), name)).state;
  return state.transactions;
}
async function fromCSV(lines) {
  const text = ['date,description,amount,account,transaction_id', ...lines].join('\n');
  return (await importCSV(emptyState(), text, 'test.csv')).state.transactions;
}
const TOTAL_FIELDS = ['month', 'income_cents', 'expenses_cents', 'refunds_cents', 'net_spending_cents', 'surplus_cents', 'excluded_transfers', 'excluded_unknown'];
const pick = (obj, keys) => Object.fromEntries(keys.map(k => [k, obj[k]]));

for (const exp of [expected, ...expected.additional_months]) {
  test(`${exp.month}: every total matches expected-totals.json`, async () => {
    const totals = monthTotals(await loadDemo(), exp.month);
    assert.deepEqual(totals, pick(exp, TOTAL_FIELDS));
    for (const v of [totals.income_cents, totals.expenses_cents, totals.refunds_cents, totals.net_spending_cents, totals.surplus_cents, totals.excluded_transfers.cents, totals.excluded_unknown.cents]) {
      assert.ok(Number.isSafeInteger(v), `${v} is integer cents`);
    }
  });

  test(`${exp.month}: net spending change vs ${exp.previous_month}`, async () => {
    const c = compareMonths(await loadDemo(), exp.month, 'netSpending');
    assert.equal(c.status, 'ok');
    assert.equal(c.previous_month, exp.previous_month);
    assert.equal(c.previous_cents, monthTotals(await loadDemo(), exp.previous_month).net_spending_cents);
    assert.equal(c.change_cents, exp.change_cents);
    assert.equal(c.change_pct, exp.change_pct);
  });

  test(`${exp.month}: Financial X-Ray included rows add up to net spending`, async () => {
    const x = buildXRay(await loadDemo(), exp.month);
    assert.equal(x.ok, true);
    assert.equal(x.total_cents, exp.net_spending_cents);
    assert.equal(x.included.reduce((n, r) => n + r.display_cents, 0), exp.net_spending_cents);
    assert.equal(x.excluded.filter(r => r.reason === 'Transfer between your accounts').length, exp.excluded_transfers.count);
    assert.equal(x.excluded.filter(r => r.reason === 'Unclassified').length, exp.excluded_unknown.count);
    for (const r of x.included) {
      if (r.type === 'refund') assert.ok(r.display_cents < 0, 'refunds show as negative');
      else assert.ok(r.display_cents > 0, 'expenses show as positive');
    }
  });
}

test('earliest demo month: comparison is "unavailable", never 0', async () => {
  const tx = await loadDemo();
  assert.equal(months(tx)[0], expected.earliest_month.month);
  for (const metric of ['income', 'netSpending', 'surplus']) {
    const c = compareMonths(tx, expected.earliest_month.month, metric);
    assert.equal(c.status, expected.earliest_month.comparison);
    assert.equal(c.previous_month, expected.earliest_month.previous_month);
    assert.equal(c.previous_cents, null);
    assert.equal(c.change_cents, null);
    assert.equal(c.change_pct, null);
  }
});

test('last month with data but $0 net spending: change in cents, no percentage', async () => {
  const tx = await fromCSV([
    '2026-01-10,AUTOMATIC SAVINGS TRANSFER,-100.00,Checking,A1',
    '2026-02-03,ALDI GROCERY,-12.34,Checking,A2'
  ]);
  const c = compareMonths(tx, '2026-02', 'netSpending');
  assert.equal(c.status, 'no_baseline');
  assert.equal(c.previous_cents, 0);
  assert.equal(c.change_cents, 1234);
  assert.equal(c.change_pct, null);
});

test('percentage change rounds half-up to one decimal, away from zero', () => {
  assert.equal(pctChange(1, 16), '6.3');    // 6.25
  assert.equal(pctChange(-1, 16), '-6.3');  // -6.25
  assert.equal(pctChange(1, 8), '12.5');
  assert.equal(pctChange(-1, -16), '-6.3'); // divides by |last month|
  assert.equal(pctChange(1, 3), '33.3');
  assert.equal(pctChange(2, 3), '66.7');
  assert.equal(pctChange(0, 500), '0.0');
  assert.equal(pctChange(1, 100000), '0.0');
  assert.equal(pctChange(500, 0), null);
});

test('X-Ray reconciliation reports a mismatch instead of passing', () => {
  const r = reconcileXRay(1000, [{ display_cents: 600 }, { display_cents: 300 }]);
  assert.equal(r.ok, false);
  assert.equal(r.included_sum_cents, 900);
  assert.equal(reconcileXRay(900, [{ display_cents: 600 }, { display_cents: 300 }]).ok, true);
});

for (const s of expected.what_if) {
  test(`What If? ${s.name}`, async () => {
    const baseline = monthTotals(await loadDemo(), s.month).surplus_cents;
    assert.equal(baseline, s.baseline_surplus_cents);
    const result = calculateScenario({
      baseline, mode: s.inputs.mode, newRent: s.inputs.new_rent_cents, existingRent: s.inputs.existing_rent_cents,
      addedSpending: s.inputs.added_spending_cents, incomeAdjustment: s.inputs.income_adjustment_cents
    });
    assert.deepEqual(result, { rentDelta: s.rent_delta_cents, projected: s.projected_surplus_cents, change: s.change_cents, sixMonths: s.six_months_cents });
  });
}
