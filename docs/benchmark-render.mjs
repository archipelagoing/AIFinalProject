// Ticket 21 - CMP-1126-D2-05: turns the results files into HTML. No browser needed, so Node can test it.
// Every number shown comes from the JSON. A missing or malformed field shows "Results unavailable"
// for that part only; it never becomes a blank, a 0 or an old number.

export const UNAVAILABLE = 'Results unavailable';

const ESCAPES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
export const escapeHtml = value => String(value).replace(/[&<>"']/g, c => ESCAPES[c]);

// --- reading fields: wrong or missing data throws, and safe() turns that into "unavailable" ---

function field(source, path) {
  let value = source;
  for (const key of path.split('.')) {
    if (value === null || typeof value !== 'object' || !Object.hasOwn(value, key)) throw new Error(`Missing ${path}`);
    value = value[key];
  }
  return value;
}

function count(source, path) {
  const value = field(source, path);
  if (!Number.isInteger(value) || value < 0) throw new Error(`Not a count: ${path}`);
  return value;
}

function text(source, path) {
  const value = field(source, path);
  if (typeof value !== 'string' || !value.trim()) throw new Error(`Not text: ${path}`);
  return escapeHtml(value);
}

// The ablation stores its averages as text ("2.29"), so every machine writes the same digits.
function decimal(source, path) {
  const value = field(source, path);
  if (typeof value !== 'string' || !/^\d+(\.\d+)?$/.test(value)) throw new Error(`Not a decimal: ${path}`);
  return value;
}

function list(source, path) {
  const value = field(source, path);
  if (!Array.isArray(value)) throw new Error(`Not a list: ${path}`);
  return value;
}

function object(source, path) {
  const value = field(source, path);
  if (value === null || typeof value !== 'object' || Array.isArray(value) || !Object.keys(value).length) {
    throw new Error(`Not a filled object: ${path}`);
  }
  return value;
}

function score(source) {
  const passed = count(source, 'passed');
  const total = count(source, 'total');
  if (total === 0 || passed > total) throw new Error('Impossible score');
  return { passed, total };
}

function safe(render) {
  try {
    return render();
  } catch {
    return `<p class="unavailable">${UNAVAILABLE}</p>`;
  }
}

const plural = (n, word) => (n === 1 ? word : `${word}s`);
// Category names come from the file; only these two need more than underscores removed.
const CATEGORY_NAMES = { missing_partial: 'Missing and partial months', what_if_guess: 'What If? and Guess' };
const label = key => (Object.hasOwn(CATEGORY_NAMES, key) ? CATEGORY_NAMES[key]
  : escapeHtml(key.replaceAll('_', ' ').replace(/^./, c => c.toUpperCase())));
const bullets = items => `<ul>${items.map(item => `<li>${item}</li>`).join('')}</ul>`;

// --- sections --------------------------------------------------------------------------------

function card(title, body) {
  return `<article class="card"><h3>${title}</h3>${safe(body)}</article>`;
}

export function renderScorecards(benchmark, checks) {
  return [
    card('Finance accuracy', () => {
      const { passed, total } = score(field(benchmark, 'summary'));
      return `<p class="score">${passed}/${total}</p><p>money questions answered exactly right</p>`;
    }),
    card('Unverified numbers shown', () => {
      const shown = count(checks, 'grounding.unsupported_claims_shown');
      const answers = count(checks, 'grounding.answers_checked');
      const blocked = count(checks, 'grounding.unsupported_claims_blocked');
      if (answers === 0) throw new Error('No answers were checked');
      return `<p class="score">${shown}</p><p>across ${answers} recorded test ${plural(answers, 'answer')}; `
        + `${blocked} unsupported ${plural(blocked, 'claim')} blocked</p>`;
    }),
    card('Open P0/P1 finance bugs', () => {
      const open = count(checks, 'bugs.open_p0_p1');
      const bugs = list(checks, 'bugs.open');
      if (bugs.length !== open) throw new Error('Bug count and bug list disagree');
      const detail = open
        ? bullets(bugs.map(bug => `<strong>${text(bug, 'severity')}</strong> ${text(bug, 'title')}`))
        : '<p>none on the bug list</p>';
      return `<p class="score">${open}</p>${detail}`;
    }),
  ].join('');
}

export function renderCategories(benchmark) {
  return safe(() => {
    const rows = Object.entries(object(benchmark, 'by_category')).map(([name, result]) => {
      const { passed, total } = score(result);
      const failed = total - passed;
      return `<tr${failed ? ' class="has-failures"' : ''}><th scope="row">${label(name)}</th>`
        + `<td>${passed}/${total}</td><td>${failed ? `${failed} failed` : 'All passed'}</td></tr>`;
    });
    return '<table><thead><tr><th scope="col">Category</th><th scope="col">Passed</th><th scope="col">Result</th></tr></thead>'
      + `<tbody>${rows.join('')}</tbody></table>`;
  });
}

const ABLATION_COLUMNS = { duplicate_pairs: 'Repeated pairs', weak_cards: 'Weak cards', cards_shown: 'Cards shown' };

export function renderAblation(ablation) {
  return safe(() => {
    const pairs = count(ablation, 'meta.month_pairs');
    const average = (config, metric) => decimal(ablation, `summary.${config}.${metric}.average`);
    const months = (config, name) => count(ablation, `summary.${config}.${name}`);
    const findings = [
      `<strong>Duplicate removal:</strong> without it, an average month shows ${average('B_no_diversity', 'duplicate_pairs')} `
        + `pairs of cards telling the same story. With it: ${average('A_full', 'duplicate_pairs')}.`,
      `<strong>Evidence minimum:</strong> without it, an average month shows ${average('C_no_evidence_min', 'weak_cards')} `
        + `cards backed by too few transactions. With it: ${average('A_full', 'weak_cards')}.`,
      `<strong>Scoring by size only:</strong> different cards appear in ${months('D_size_only', 'months_with_different_cards')} `
        + `of ${pairs} months, and only the order changes in ${months('D_size_only', 'months_reordered_only')}.`,
    ];
    const rows = Object.keys(object(ablation, 'configs')).map(name => {
      const cells = Object.keys(ABLATION_COLUMNS).map(metric => `<td>${average(name, metric)}</td>`).join('');
      return `<tr><th scope="row">${text(ablation, `configs.${name}.label`)}</th>${cells}`
        + `<td>${months(name, 'months_with_different_cards')} of ${pairs}</td></tr>`;
    });
    const heads = Object.values(ABLATION_COLUMNS).map(title => `<th scope="col">${title}</th>`).join('');
    return bullets(findings)
      + '<p class="table-note">Average per month. Each test after the first changes one rule.</p>'
      + '<div class="table-scroll" tabindex="0" role="region" aria-label="Ranking test results"><table>'
      + `<thead><tr><th scope="col">Rules used</th>${heads}<th scope="col">Months with different cards</th></tr></thead>`
      + `<tbody>${rows.join('')}</tbody></table></div>`;
  });
}

// Fixed sentences describe scope only, never a result.
const CAVEATS = [
  'All data is fictional. No real bank statement was used.',
  'These scores test the finance calculations, not the language model.',
  'The unverified-numbers check uses recorded test answers, not live conversations.',
  'The public demo runs no hosted AI and connects to no bank.',
  'There are no confidence intervals yet. They are planned for Gate 6.',
];

export function renderCaveats(benchmark, ablation) {
  const fromFile = (source, path) => safe(() => {
    const notes = list(source, path);
    if (!notes.length || notes.some(note => typeof note !== 'string')) throw new Error(`Bad notes: ${path}`);
    return bullets(notes.map(escapeHtml));
  });
  return `${bullets(CAVEATS)}<h3>Benchmark setup</h3>${fromFile(benchmark, 'setup_notes')}`
    + `<h3>Limits of the ranking test</h3>${fromFile(ablation, 'limitations')}`;
}

function runDetails(title, source) {
  return card(title, () => {
    const changed = field(source, 'meta.uncommitted_changes');
    if (typeof changed !== 'boolean') throw new Error('Unknown code state');
    const rows = [
      ['Commit', `<code>${text(source, 'meta.git_commit')}</code>`],
      ['Data hash', `<code>${text(source, 'meta.data_sha256')}</code>`],
      ['Generated', text(source, 'meta.generated_at')],
      ['Machine', `${text(source, 'meta.os')} ${text(source, 'meta.machine')}, Python ${text(source, 'meta.python')}`],
    ];
    return `<dl>${rows.map(([name, value]) => `<div><dt>${name}</dt><dd>${value}</dd></div>`).join('')}</dl>`
      + (changed ? '<p class="run-warning">Run with uncommitted changes, so this commit alone may not reproduce it.</p>' : '');
  });
}

export function renderRunDetails(benchmark, ablation, checks) {
  return runDetails('Finance benchmark', benchmark) + runDetails('Ranking test', ablation)
    + runDetails('Release checks', checks);
}

// Keys are the element ids in benchmark.html. A file that failed to load is passed as null.
export function renderPage({ benchmark = null, ablation = null, checks = null }) {
  return {
    scorecards: renderScorecards(benchmark, checks),
    caveats: renderCaveats(benchmark, ablation),
    categories: renderCategories(benchmark),
    ablation: renderAblation(ablation),
    runs: renderRunDetails(benchmark, ablation, checks),
  };
}
