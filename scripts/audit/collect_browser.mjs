// Ticket 23 - CMP-1128-D2-03: records every number the public demo and the dashboard show.
// Opens the real pages in a browser and walks the audit's six steps. It only records; golden values are
// compared in run_audit.py.
//
// Run from the repository root: node scripts/audit/collect_browser.mjs [--shots folder]
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { openBrowser, serve } from './browser.mjs';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const OUTPUT = join(ROOT, 'docs/audit/displayed_browser.json');
const shotsAt = process.argv.indexOf('--shots');
const shots = shotsAt > 0 ? resolve(process.argv[shotsAt + 1]) : null;
if (shots) mkdirSync(shots, { recursive: true });

const FLOW_MONTH = '2026-06';
const GUESS = '2000.00';
const QUESTIONS = ['How much did I earn?', 'What were my expenses?', 'How much did I spend on groceries?',
  'What were my five largest expenses?', 'What was my surplus?'];
const { correction } = JSON.parse(readFileSync(join(ROOT, 'docs/audit/golden_demo.json'), 'utf8'));
// Months the demo does not have: a shortfall, a $0 month, then two absent months.
const BAR_TEST = `date,description,amount,account,transaction_id
2026-01-05,NORTHSTAR DESIGN PAYROLL,1000.00,Checking,B1
2026-02-05,NORTHSTAR DESIGN PAYROLL,500.00,Checking,B2
2026-02-09,ALDI GROCERY,-1000.00,Checking,B3
2026-03-05,NORTHSTAR DESIGN PAYROLL,300.00,Checking,B4
2026-03-09,ALDI GROCERY,-300.00,Checking,B5
2026-06-05,NORTHSTAR DESIGN PAYROLL,250.00,Checking,B6
`;

const items = [];
const site = await serve(join(ROOT, 'docs'));
const page = await openBrowser();
const add = (step, month, found) => items.push(...found.map(item => ({ step, month, ...item })));
const click = selector => page.run(s => { document.querySelector(s).click(); }, selector);
const choose = month => page.run(m => { const s = document.querySelector('#month'); s.value = m; s.onchange({ target: s }); }, month);

async function show(hash) {
  await page.run(h => { location.hash = h; }, hash);
  await page.until(h => !document.querySelector(`#view-${h}`).hidden, hash);
}

async function shoot(name, selector) {
  if (!shots) return;
  const clip = selector && await page.run(s => {
    const r = document.querySelector(s).getBoundingClientRect();
    return { x: r.x + scrollX, y: r.y + scrollY, width: r.width, height: r.height };
  }, selector);
  writeFileSync(join(shots, `${name}.png`), await page.screenshot(clip));
}

// Runs in the page: the visible text of tables, charts and amounts.
function readOverview() {
  const all = (selector, root = document) => [...root.querySelectorAll(selector)];
  const text = node => node.textContent.trim();
  const found = all('#metrics .metric').map(m => ({ section: 'Overview', kind: 'metric', label: text(m.querySelector('.metric-label')), text: text(m.querySelector('.metric-value')) }));
  found.push({ section: 'Where it went', kind: 'metric', label: 'Net spending', text: text(document.querySelector('.donut strong')) });
  found.push({ section: 'Where it went', kind: 'table', columns: ['Category', 'Net spending'], rows: all('.spend-row').map(r => [text(r.querySelector('span')), text(r.querySelector('strong'))]) });
  const stops = [...document.querySelector('.donut').getAttribute('style').matchAll(/([\d.]+)% ([\d.]+)%/g)].map(m => [Number(m[1]), Number(m[2])]);
  found.push({ section: 'Where it went', kind: 'donut', stops });
  found.push({ section: 'Overview', kind: 'text', text: text(document.querySelector('#quality summary')) });
  for (const li of all('#quality li')) found.push({ section: 'Overview', kind: 'text', text: text(li) });
  found.push({ section: 'Overview', kind: 'text', text: text(document.querySelector('#dataset-detail')) });
  found.push({ section: 'Recent transactions', kind: 'table', columns: ['Transaction', 'Amount'], rows: all('#recent tbody tr').map(r => [text(r.querySelector('.description').firstChild), text(r.querySelector('.amount'))]) });
  return found;
}

// above and below: how far, in px, each bar reaches from the $0 line.
function readBars() {
  const text = node => node.textContent.trim();
  return [{ section: 'The bigger picture', kind: 'bars', columns: [...document.querySelectorAll('.history-column')].map(column => {
    const bar = column.querySelector('.history-bar'), shown = { label: text(column.querySelector('small')), text: text(column.querySelector('.bar-value')) };
    if (!bar) return shown;
    const box = bar.getBoundingClientRect(), zero = column.querySelector('.history-zero').getBoundingClientRect().top;
    return { ...shown, month: column.querySelector('button').dataset.month, above: zero - box.top, below: box.bottom - zero };
  }) }];
}

function readBlock(selector, section) {
  const root = document.querySelector(selector), text = node => node.textContent.replace(/\s+/g, ' ').trim();
  const tables = [...root.querySelectorAll('table')].map(t => ({ section, kind: 'table', columns: [...t.querySelectorAll('thead th')].map(text),
    rows: [...t.querySelectorAll('tbody tr')].map(r => [...r.children].map(c => text(c.classList.contains('description') ? c.firstChild : c))) }));
  const copy = root.cloneNode(true);
  copy.querySelectorAll('table, details.quality-warning, .wrapped-progress, button').forEach(node => node.remove());
  const lines = [...copy.querySelectorAll('p, li, h2, h3, dt, dd, .result-amount, .six-month strong, .formula-row, .answer-value, .wrapped-heatmap span')]
    .filter(node => !node.querySelector('p, li')).map(node => (node.title && node.matches('span') ? node.title : text(node))).filter(line => /\d/.test(line));
  return [...lines.map(line => ({ section, kind: 'text', text: line })), ...tables];
}

async function wrapped(step) {
  await show('wrapped');
  await click('[data-wrapped-card="0"]');
  await page.run(value => { document.querySelector('#wrapped-guess').value = value; document.querySelector('[data-wrapped-guess-form]').requestSubmit(); }, GUESS);
  for (let card = 1; card < 7; card++) {
    await click(`[data-wrapped-card="${card}"]`);
    add(step, FLOW_MONTH, await page.run(readBlock, '#wrapped-story', `Wrapped card ${card + 1}`));
    if (step.startsWith('2') && card === 5) await shoot('demo_wrapped_heatmap', '#wrapped-story');
  }
}

async function ask(step) {
  await show('ask');
  for (const question of QUESTIONS) {
    await page.run(q => { document.querySelector('#question').value = q; document.querySelector('#ask-form').requestSubmit(); }, question);
    await page.until(q => document.querySelector('.user-message p')?.textContent === q && Boolean(document.querySelector('.answer-value')), question);
    add(step, FLOW_MONTH, await page.run(readBlock, '#answer .assistant-message', `Ask: ${question}`));
  }
}

async function evidence(step) {
  await show('overview');
  for (const key of ['income', 'expenses', 'surplus']) {
    await click(`[data-metric="${key}"]`);
    add(step, FLOW_MONTH, await page.run(readBlock, '#modal-content', `Sources: ${key}`));
    await click('#close-modal');
  }
}

async function overview(step, month) {
  await show('overview');
  await choose(month);
  add(step, month, await page.run(readOverview));
  add(step, month, await page.run(readBars));
}

try {
  await page.goto(`${site.url}/index.html`);
  await page.until(() => document.readyState === 'complete' && document.querySelector('#demo-button')?.onclick !== null);
  await click('#demo-button');
  await page.until(() => document.querySelectorAll('#month option').length === 6);
  for (let n = 1; n <= 6; n++) await overview('1 load demo', `2026-0${n}`);
  await shoot('demo_overview_charts', '.overview-grid');
  await wrapped('2 Wrapped');
  await evidence('3 evidence');
  await ask('3 evidence');

  await show('transactions');
  const row = await page.run(id => [...document.querySelectorAll('#transaction-table tr')]
    .find(tr => tr.textContent.includes(id)).querySelector('[data-edit]').dataset.edit, correction.transaction_id);
  await page.run((id, type, category) => {
    document.querySelector(`#transaction-table [data-edit="${id}"]`).click();
    document.querySelector('#edit-type').value = type;
    document.querySelector('#edit-category').value = category;
    document.querySelector('#edit-form').requestSubmit();
  }, row, correction.type, correction.category);
  await page.until(() => document.querySelector('#notice').textContent.startsWith('Classification saved'));
  await overview('4 after correction', FLOW_MONTH);
  await evidence('4 after correction');
  await ask('4 after correction');
  await wrapped('5 Wrapped again');

  await show('whatif');
  await page.run(() => {
    document.querySelector('#new-rent').value = '1475.00';
    document.querySelector('#confirm-rent').checked = true;
    document.querySelector('#scenario-form').requestSubmit();
  });
  add('6 What If?', FLOW_MONTH, await page.run(readBlock, '#scenario-result', 'What If?'));

  // Phone width: no amount may be cut off or leave the screen.
  await page.resize(390, 844);
  for (const view of ['overview', 'wrapped', 'ask', 'whatif']) {
    await show(view);
    const cut = await page.run(() => {
      const leaves = [...document.querySelectorAll('main *')].filter(n => !n.children.length && /\$\d/.test(n.textContent) && n.offsetParent);
      const bad = n => {
        const r = n.getBoundingClientRect();
        return !n.closest('.table-scroll') && (r.right > innerWidth + 1 || r.left < -1 || (getComputedStyle(n).overflowX !== 'visible' && n.scrollWidth > n.clientWidth + 1));
      };
      // Amounts that run into each other, or bars over the month names, are as unreadable as cut ones.
      const bars = [...document.querySelectorAll('.bar-value')].filter(n => n.offsetParent).map(n => { const g = document.createRange(); g.selectNodeContents(n); return g.getBoundingClientRect(); });
      const overlap = bars.some((r, i) => i && r.left < bars[i - 1].right)
        || [...document.querySelectorAll('.history-column')].filter(c => c.offsetParent)
          .some(c => c.querySelector('.history-plot').getBoundingClientRect().bottom > c.querySelector('small').getBoundingClientRect().top);
      return { amounts: leaves.length, cut: leaves.filter(bad).map(n => n.textContent), bar_labels_overlap: overlap };
    });
    items.push({ step: 'phone width', month: FLOW_MONTH, section: view, kind: 'phone', ...cut });
    if (view === 'overview') await shoot('phone_overview_charts', '.overview-grid');
  }
  await page.resize(1280, 900);

  // Surplus bars on a made-up file, in an empty workspace.
  await page.run(() => localStorage.clear());
  await page.goto(`${site.url}/index.html?bars`);
  await page.until(() => location.search === '?bars' && document.querySelector('#empty')?.hidden === false && document.querySelector('#file-input')?.onchange);
  await page.run(csv => {
    const files = new DataTransfer();
    files.items.add(new File([csv], 'bars.csv', { type: 'text/csv' }));
    const input = document.querySelector('#file-input');
    input.files = files.files;
    input.dispatchEvent(new Event('change'));
  }, BAR_TEST);
  await page.until(() => document.querySelectorAll('.history-bar').length === 4);
  add('surplus bar test file', '2026-06', await page.run(readBars));
  await shoot('demo_bars_test_file', '#history');

  await page.goto(`${site.url}/benchmark.html`);
  await page.until(() => document.querySelector('#runs dl'));
  for (const id of ['scorecards', 'categories', 'errors', 'ablation', 'runs']) {
    items.push(...(await page.run(readBlock, `#${id}`, id)).map(item => ({ step: 'dashboard', month: null, ...item })));
  }
  await shoot('dashboard');
} finally {
  await page.close();
  site.close();
}
writeFileSync(OUTPUT, `{"items": [\n${items.map(item => JSON.stringify(item)).join(',\n')}\n]}\n`);
console.log(`Wrote docs/audit/displayed_browser.json: ${items.length} items`);
