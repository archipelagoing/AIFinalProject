// Ticket 21 - CMP-1126-D2-05. Acceptance: "All numbers pulled from result JSON, not hardcoded."
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { renderPage, UNAVAILABLE } from '../docs/benchmark-render.mjs';

const read = path => readFileSync(new URL(`../docs/${path}`, import.meta.url), 'utf8');
const saved = () => ({
  benchmark: JSON.parse(read('data/benchmark_results.json')),
  ablation: JSON.parse(read('data/ablation_results.json')),
  checks: JSON.parse(read('data/release_checks.json')),
  robustness: JSON.parse(read('data/robustness_results.json')),
});
const html = results => Object.values(renderPage(results)).join('\n');
const visible = markup => markup.replace(/<[^>]*>/g, ' ');
const times = (markup, part) => markup.split(part).length - 1;

// Made-up results. Every number starts with the digit n, so fake(7) and fake(8) share none.
function fake(n) {
  const at = i => Number(`${n}${i}`);
  const metric = i => ({ average: `${n}.${i}` });
  const meta = { git_commit: `${n}01`, uncommitted_changes: false, data_sha256: `${n}02`, python: `${n}03`,
    os: 'TestOS', machine: 'test', generated_at: `${n}04` };
  const config = i => ({ duplicate_pairs: metric(`${i}1`), weak_cards: metric(`${i}2`), cards_shown: metric(`${i}3`),
    months_with_different_cards: at(`${i}4`), months_reordered_only: at(`${i}5`) });
  const interval = (passed, total, i) => ({ passed, total, wilson: { low: `${n}.${i}1`, high: `${n}.${i}2` } });
  const square = i => ({ passed: at(`${i}1`) + at(`${i}2`), total: at(`${i}1`) + at(`${i}2`) + at(`${i}3`) + at(`${i}4`),
    labels: ['x', 'y'], matrix: { x: { x: at(`${i}1`), y: at(`${i}3`) }, y: { x: at(`${i}4`), y: at(`${i}2`) } } });
  const names = ['A_full', 'B_no_diversity', 'C_no_evidence_min', 'D_size_only'];
  return {
    benchmark: { meta, setup_notes: [`note ${n}05`], summary: { passed: at(10), total: at(99) },
      by_category: { refunds: { passed: at(11), total: at(12) }, rounding: { passed: at(20), total: at(20) } } },
    ablation: { meta: { ...meta, month_pairs: at(13) }, limitations: [`limit ${n}06`],
      configs: Object.fromEntries(names.map(name => [name, { label: name }])),
      summary: Object.fromEntries(names.map((name, i) => [name, config(i + 2)])) },
    checks: { meta, grounding: { answers_checked: at(14), unsupported_claims_shown: at(15), unsupported_claims_blocked: at(16) },
      bugs: { open_p0_p1: n, open: Array.from({ length: n }, () => ({ severity: 'P1', title: `bug ${n}07` })) } },
    robustness: { meta, limitations: [`range limit ${n}08`], method: { confidence: at(5), wilson: 'Wilson' },
      finance: { overall: interval(at(10), at(99), 61),
        by_category: { refunds: interval(at(11), at(12), 62), rounding: interval(at(20), at(20), 63) } },
      routing: { ...square(71), wrong_tool_used: at(75), wrong_details: at(76), turned_away: at(77) },
      grounding: { ...square(81), wrongly_shown_as_backed: at(85), held_back: at(86) } },
  };
}

// Fixed labels that contain a digit but are not results.
const numbersIn = results => new Set(
  visible(html(results)).replace(/P0\/P1|\bP1\b/g, '').match(/\d+(\.\d+)?/g));

test('every number on the page changes when the results files change', () => {
  const [first, second] = [numbersIn(fake(7)), numbersIn(fake(8))];
  assert.ok(first.size > 25, `only ${first.size} numbers found`);
  // "1 failed" (12 - 11) is worked out from the file, so it is the same for both fakes.
  assert.deepEqual([...first].filter(value => second.has(value)), ['1']);
});

test('the HTML file itself contains no number', () => {
  assert.doesNotMatch(visible(read('benchmark.html').split('</head>')[1]), /\d/);
});

test('the saved results files fill every section', () => {
  const results = saved();
  const page = renderPage(results);
  assert.ok(!html(results).includes(UNAVAILABLE));
  assert.ok(page.scorecards.includes(`${results.benchmark.summary.passed}/${results.benchmark.summary.total}`));
  assert.ok(page.ablation.includes(results.ablation.summary.B_no_diversity.duplicate_pairs.average));
  assert.equal(times(page.categories, '<tr'), Object.keys(results.benchmark.by_category).length + 1);
  for (const limit of results.ablation.limitations) assert.ok(page.caveats.includes(limit));
  for (const { meta } of Object.values(results)) {
    for (const key of ['git_commit', 'data_sha256', 'generated_at']) assert.ok(page.runs.includes(meta[key]));
  }
});

test('the benchmark summary and categories agree with its cases', () => {
  const { summary, by_category: categories, cases } = saved().benchmark;
  const add = key => Object.values(categories).reduce((sum, row) => sum + row[key], 0);
  assert.deepEqual([summary.passed, summary.total], [cases.filter(row => row.pass).length, cases.length]);
  assert.deepEqual([add('passed'), add('total')], [summary.passed, summary.total]);
});

test('a file that did not load shows "unavailable" only where it is needed', () => {
  const page = renderPage({ ...saved(), checks: null });
  assert.equal(times(page.scorecards, UNAVAILABLE), 2);
  assert.match(page.scorecards, /\d+\/\d+/);
  assert.ok(!page.categories.includes(UNAVAILABLE));
  const none = renderPage({});
  assert.equal(times(none.scorecards, UNAVAILABLE), 3);
  for (const section of Object.values(none)) assert.ok(section.includes(UNAVAILABLE));
  assert.match(none.caveats, /All data is fictional/, 'the fixed caveats stay visible');
});

test('a missing or wrong field is never shown as a score', () => {
  for (const bad of [undefined, null, '97', -1, 1.5, NaN]) {
    const results = fake(7);
    results.benchmark.summary.passed = bad;
    const { scorecards } = renderPage(results);
    assert.equal(times(scorecards, UNAVAILABLE), 1, String(bad));
    assert.doesNotMatch(scorecards, /undefined|null|NaN/);
  }
  const impossible = fake(7);
  impossible.benchmark.summary = { passed: 5, total: 4 };
  assert.ok(renderPage(impossible).scorecards.includes(UNAVAILABLE));
  const disagree = fake(7);
  disagree.checks.bugs.open_p0_p1 = 0;
  assert.ok(renderPage(disagree).scorecards.includes(UNAVAILABLE), 'a 0 beside a list of open bugs');
});

test('zero open bugs is shown as 0', () => {
  const results = fake(7);
  results.checks.bugs = { open_p0_p1: 0, open: [] };
  assert.match(renderPage(results).scorecards, /<p class="score">0<\/p><p>none on the bug list/);
});

test('text from the files is escaped', () => {
  const attack = '<img src=x onerror="alert(1)">';
  const results = fake(7);
  results.benchmark.by_category = { [attack]: { passed: 1, total: 1 } };
  results.benchmark.setup_notes = [attack];
  results.benchmark.meta = { ...results.benchmark.meta, git_commit: attack };
  results.ablation.limitations = [attack];
  results.ablation.configs.A_full.label = attack;
  results.checks.bugs = { open_p0_p1: 1, open: [{ severity: 'P1', title: attack }] };
  const markup = html(results);
  assert.ok(!markup.includes('<img'));
  assert.equal(times(markup, '&lt;img'), 6);
});

test('a run with uncommitted changes is labelled', () => {
  const results = fake(7);
  assert.doesNotMatch(renderPage(results).runs, /uncommitted/);
  results.checks.meta = { ...results.checks.meta, uncommitted_changes: true };
  assert.equal(times(renderPage(results).runs, 'uncommitted'), 1);
});

// Ticket 22 - CMP-1128-D2-01: ranges and error tables.

test('the saved ranges belong to the saved scores', () => {
  const { benchmark, robustness } = saved();
  const same = ({ passed, total }) => ({ passed, total });
  assert.deepEqual(same(robustness.finance.overall), same(benchmark.summary));
  assert.deepEqual(Object.fromEntries(Object.entries(robustness.finance.by_category).map(([k, v]) => [k, same(v)])),
    benchmark.by_category);
  const { low, high } = robustness.finance.overall.wilson;
  assert.ok(renderPage(saved()).scorecards.includes(`${low}–${high}%`));
});

test('a missing or outdated range is not shown, and the score stays', () => {
  for (const change of [r => { r.robustness = null; }, r => { r.robustness.finance.overall.passed -= 1; },
    r => { r.robustness.finance.overall.wilson.low = 96.3; }, r => { r.robustness.finance.overall.wilson.low = '100.1'; }]) {
    const results = saved();
    change(results);
    const { scorecards } = renderPage(results);
    assert.equal(times(scorecards, UNAVAILABLE), 1);
    assert.ok(scorecards.includes(`${results.benchmark.summary.passed}/${results.benchmark.summary.total}`));
    assert.doesNotMatch(scorecards, /confidence interval/);
  }
});

test('an error table that does not add up is not shown', () => {
  const results = saved();
  results.robustness.grounding.matrix.missing_coverage.source_backed += 1;
  const { errors } = renderPage(results);
  assert.equal(times(errors, UNAVAILABLE), 1);
  assert.equal(times(errors, '<table'), 1);
});

test('the cells that must be zero are marked', () => {
  const { errors } = renderPage(saved());
  const [routing, states] = errors.split('Showing the right answer state');
  assert.equal(times(routing, 'must-be-zero'), 7 * 5 - 5);
  assert.equal(times(states, 'must-be-zero'), 3);
  assert.doesNotMatch(errors, /must-be-zero">[1-9]/);
});
