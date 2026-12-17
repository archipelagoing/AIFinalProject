// Ticket CMP-1126-D2-04: browser-demo regressions. Bug table: docs/bugfixes-d2-04.md.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { calculateScenario, classify } from '../docs/engine.js';

const labels = JSON.parse(readFileSync(new URL('./python/fixtures/golden_import_labels.json', import.meta.url), 'utf8')).cases;

for (const c of labels) {
  test(`${c.bug}: ${c.description} ${c.amount_cents} is ${c.type}`, () => {
    const actual = classify(c.description, c.amount_cents);
    assert.deepEqual([actual.predicted_type, actual.predicted_category], [c.type, c.category]);
  });
}

// By hand: surplus 747.06 - 200.00 = 547.06; 547.06 x 6 = 3282.36.
for (const rent of [{ mode: 'replace', existingRent: 130000, newRent: 150000 }, { mode: 'additional', newRent: 20000 }]) {
  test(`Edge 10: rent +$200 in ${rent.mode} mode matches the hand calculation`, () => {
    assert.deepEqual(calculateScenario({ baseline: 74706, ...rent }),
      { rentDelta: 20000, projected: 54706, change: -20000, sixMonths: 328236 });
  });
}
