import { TYPES, CATEGORIES, emptyState, importCSV, summarize, months, monthName, money, effective, correctTransaction, parseMoney, calculateScenario, rentCandidates, askQuestion } from './engine.js';
import { loadState, saveState, clearState, loadWrappedStory, saveWrappedStory } from './storage.js';
import { describeToolError } from './tool-errors.js';
import { buildDailyHeatmap, buildWrappedAward } from './wrapped.js';
import { PIG_STATES, transitionPigState } from './pig.js';

const $ = selector => document.querySelector(selector);
const TONE_STORAGE_KEY = 'compass:chat-tone:1';
const CONFESSIONAL_STORAGE_KEY = 'compass:confessional-context:1';
const WRAPPED_CONTEXT_KEY = 'compass:wrapped-context:1';
const TONE_TEMPLATES = {
  gentle: ['The menu made a strong case.', 'Your money had places to be.', 'Look at that little plot twist.', 'The fridge had a full agenda.', 'The receipts brought supporting documentation.', 'A small but memorable cameo.', 'The numbers came prepared.', 'Your budget had a busy little month.', 'The evidence is lined up and ready.', 'This category made an appearance.', 'The month has entered the chat.', 'Your spending left a paper trail.', 'The total has reported for duty.', 'A few purchases wanted the spotlight.', 'The receipts are telling the story.', 'Your money took the scenic route.', 'This number joined the group project.', 'The source rows brought receipts and opinions.', 'The month had a few surprises.', 'Everything is accounted for, receipts included.'],
  roast: ['Cute. Your wallet may want a private moment.', 'As if your budget was invited.', 'Okay, financial glow-up. We see you.', 'Finally, someone brought something to the relationship.', 'They clearly thought they were the main event.', 'Apparently, the kitchen needed a little retail therapy.', 'That expense was very confident for something your budget clearly did not approve.', 'Your wallet saw the total and chose silence. Honestly, relatable.', 'The spending is giving “I’ll worry about it later.” Later has arrived.'],
  dry: ['Noted.', 'That is a lot of leaving the house.', 'Nice. Keep that up.', 'They were not small.', 'The fridge should be thrilled.', 'Your budget was optimistic.', 'That was not a small purchase.', 'The money is gone. The receipt remains.']
  ,brutal: ['Your kitchen is filing a missing-person report.', 'Your budget did not survive the month.', 'Stunning. A responsible decision finally appeared.', 'They saw your bank account and took that personally.', 'Please tell the fridge something made it inside.', 'At this point, your kitchen is decorative.', 'Your spending has a pattern. Unfortunately, it has a spending pattern.', 'The receipts are not judging you. They are simply presenting evidence.', 'Your wallet has requested a short leave of absence.', 'That purchase had confidence. The budget did not.', 'The money left quickly and made no attempt to say goodbye.', 'Your financial plan appears to be more of a creative writing exercise.', 'Somewhere, a savings goal just felt a disturbance.', 'The receipt is long enough to have its own character arc.']
};
const escape = value => String(value).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
let state = emptyState(), selectedMonth = '', currentAnswer = null, scenarioInputs = null, storageProblem = '', answerState = 'idle', pigState = 'idle';
function setPigState(next, label) {
  const pig = $('#pig-companion');
  if (!pig) return;
  if (!PIG_STATES.includes(next)) return;
  if (pigState !== next) {
    const event = next === 'listening' ? 'focus' : next === 'thinking' ? 'submit' : next === 'reveal' ? 'success' : next === 'supportive' ? 'partial' : 'reset';
    try { pigState = transitionPigState(pigState, event); } catch { pigState = next; }
  }
  pig.dataset.state = next;
  pig.setAttribute('aria-label', `Compass flying ceramic piggy bank companion, ${label}`);
  const status = pig.querySelector('.pig-companion-status');
  if (status) status.textContent = label;
}
function renderConfessionalMemory() {
  const text = $('#confessional-text'), consent = $('#confessional-consent'), status = $('#confessional-status');
  if (!text || !consent || !status) return;
  try {
    const saved = JSON.parse(localStorage.getItem(CONFESSIONAL_STORAGE_KEY) || 'null');
    text.value = saved?.text || '';
    consent.checked = Boolean(saved?.consented);
    status.textContent = saved?.text ? 'Saved as optional context only. It is not evidence and does not affect totals.' : 'Nothing saved.';
  } catch { status.textContent = 'Optional context is unavailable in this browser.'; }
}
function renderHandoffContext() {
  const node = $('#wrapped-context');
  if (!node) return;
  try {
    const saved = JSON.parse(localStorage.getItem(WRAPPED_CONTEXT_KEY) || 'null');
    node.hidden = !saved?.cardKey;
    node.innerHTML = saved?.cardKey ? `<strong>Wrapped context:</strong> ${escape(saved.context)}<span class="small muted"> Chat facts use the same selected month and deterministic calculations.</span> <a class="text-link" href="#wrapped">Return to this round →</a>` : '';
  } catch { node.hidden = true; node.innerHTML = ''; }
}
try { state = loadState(localStorage); } catch { storageProblem = 'Saved data could not be opened. Storage may be blocked or the saved format may be invalid. Clear saved data to reset it; no saved records were overwritten.'; }
const colors = ['#315942', '#5f8f68', '#b86b45', '#c79a35', '#aeb7b2', '#c9d9bf'];
const titles = {
  overview: ['Your money, in perspective.', 'Understand where you are. Explore where you could go.'],
  transactions: ['The details make the difference.', 'Review the source. Keep your picture of spending accurate.'],
  ask: ['A question worth asking.', 'Real calculations, with the transactions to back them up.'],
  whatif: ['Make room for what’s next.', 'Explore how a recurring change could reshape your monthly surplus.'],
  wrapped: ['Your month, in a few moments.', 'A local story from imported activity, with its coverage limits in view.']
};
function notice(message, error = false) {
  $('#notice').textContent = message;
  $('#notice').classList.toggle('error', error);
  $('#notice').setAttribute('role', error ? 'alert' : 'status');
  $('#notice').hidden = !message;
}
function commit(next) {
  if (storageProblem) throw new Error('Saved storage could not be loaded. Clear Compass data before importing to avoid overwriting it.');
  try { saveState(localStorage, next); } catch { throw new Error('Could not save to this browser. Storage may be full or disabled. Previous data is unchanged; try clearing browser space.'); }
  state = next;
}
function showModal(title, html) {
  $('#modal-title').textContent = title;
  $('#modal-content').innerHTML = html;
  if (!$('#modal').open) $('#modal').showModal();
}
$('#close-modal').onclick = () => $('#modal').close();
$('#modal').addEventListener('click', event => { if (event.target === $('#modal')) { const r = $('#modal').getBoundingClientRect(); if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) $('#modal').close(); } });

function table(rows, editable = false) {
  if (!rows.length) return '<p class="no-results">No matching transactions for this view.</p>';
  return `<div class="table-scroll"><table><thead><tr><th>Date</th><th>Transaction</th><th>Category / type</th><th class="amount">Amount</th>${editable ? '<th>Review</th>' : ''}</tr></thead><tbody>${rows.map(raw => {
    const t = effective(raw);
    return `<tr><td>${escape(t.date.slice(5))}<br><small class="muted">${escape(t.date.slice(0, 4))}</small></td><td class="description">${escape(t.description)}<small>${escape(t.account)} · ${escape(t.source_transaction_id || `row ${t.source_row_number}`)}</small></td><td><span class="tag ${t.type === 'unknown' ? 'unknown' : ''}">${escape(t.category)}</span><br><small class="muted">${escape(t.type)}${t.reviewed ? ' · reviewed' : ''}</small></td><td class="amount ${t.amount_cents > 0 ? 'positive' : ''}">${t.amount_cents > 0 ? '+' : ''}${money(t.amount_cents)}</td>${editable ? `<td><button class="edit-button" data-edit="${escape(t.id)}" aria-label="Review ${escape(t.description)} on ${escape(t.date)}">Review</button></td>` : ''}</tr>`;
  }).join('')}</tbody></table></div>`;
}
function warnings(summary) {
  return `<details class="quality-warning"><summary>${summary.unknown.length ? `${summary.unknown.length} unresolved transaction(s), ${money(summary.unknown.reduce((n, t) => n + Math.abs(t.amount_cents), 0))} excluded · ` : ''}Coverage and exclusions — inspect before relying on totals</summary><ul>${summary.warnings.map(x => `<li>${escape(x)}</li>`).join('')}<li>Verified means classified by rules or your corrections, not reconciled to a bank balance.</li></ul></details>`;
}
function evidence(summary, rows, label = 'Inspect source transactions') {
  return `<details class="evidence"><summary>${escape(label)} (${rows.length})</summary><p class="small muted">Period: ${escape(monthName(summary.month))}. Source amount, account, date, description, and ID are preserved from the statement.</p>${table(rows)}</details>`;
}
function render() {
  const available = months(state.transactions);
  if (!available.includes(selectedMonth)) selectedMonth = available.includes('2026-05') ? '2026-05' : available.at(-1) ?? '';
  $('#month').innerHTML = available.map(m => `<option value="${m}" ${m === selectedMonth ? 'selected' : ''}>${monthName(m)}</option>`).join('') || '<option>No statements yet</option>';
  $('#month').disabled = !available.length;
  $('#row-count').textContent = state.transactions.length;
  const page = Object.hasOwn(titles, location.hash.slice(1)) ? location.hash.slice(1) : 'overview';
  if (page !== 'ask') setPigState('idle', 'ready');
  else if (!currentAnswer) setPigState('idle', 'ready for a question');
  else if (answerState === 'loading') setPigState('thinking', 'checking your question');
  else if (answerState === 'complete') setPigState('reveal', 'calculation ready');
  document.querySelectorAll('[data-page]').forEach(a => { a.classList.toggle('active', a.dataset.page === page); if (a.dataset.page === page) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
  $('#page-label').textContent = ({ overview: 'Overview', transactions: 'Transactions', ask: 'Ask Compass', whatif: 'What If?', wrapped: 'Wrapped' })[page];
  $('#heading').textContent = titles[page][0]; $('#subtitle').textContent = titles[page][1];
  document.querySelectorAll('.view').forEach(v => { v.hidden = v.id !== `view-${page}`; });
  $('#empty').hidden = available.length > 0 || page === 'ask' || page === 'wrapped';
  $('#wrapped-empty').hidden = available.length > 0 || page !== 'wrapped';
  $('#workspace').hidden = !available.length && page !== 'ask';
  if (!available.length) {
    if (page === 'ask') {
      setPigState('supportive', 'waiting for statement activity');
      $('#chat-empty').hidden = false;
      $('#chat-empty').textContent = 'No statement data is loaded yet. Import a CSV or load the fictional demo to ask a question.';
      $('#answer').innerHTML = '';
    }
    return;
  }
  $('#chat-local-badge').textContent = '⌂ Local AI off · deterministic';
  renderConfessionalMemory();
  renderHandoffContext();
  const summary = summarize(state.transactions, selectedMonth);
  const allDemo = state.imports.every(i => i.fictional_demo === true);
  $('#dataset-label').textContent = allDemo ? 'Fictional demo data' : 'Imported statement data';
  $('#dataset-detail').textContent = `· ${state.transactions.length} transactions · ${new Set(state.transactions.map(t => t.account)).size} accounts`;
  $('#quality').innerHTML = warnings(summary);
  renderWrapped(summary);
  $('#metrics').innerHTML = [
    ['Verified income', summary.income, 'Income transactions only', '↓', 'income'],
    ['Net expenses', summary.expenses, 'Expenses, less refunds', '↑', 'expenses'],
    ['Verified surplus', summary.surplus, 'Income minus net expenses', '↗', 'surplus']
  ].map(([label, value, note, icon, key], i) => `<button class="metric ${i === 2 ? 'featured' : ''}" data-metric="${key}"><span class="metric-label">${label}</span><span class="metric-icon" aria-hidden="true">${icon}</span><span class="metric-value ${value < 0 ? 'negative-text' : ''}">${money(value)}</span><span class="metric-note">${note}<span aria-hidden="true"> ↗</span></span></button>`).join('');
  renderSpending(summary); renderHistory();
  $('#recent').innerHTML = table([...summary.rows].sort((a, b) => b.date.localeCompare(a.date)).slice(0, 5), true);
  $('#review-count').textContent = `${summary.reviewed} / ${summary.rows.length} reviewed`;
  renderTransactions();
  renderRent(summary);
  renderScenario(summary);
  renderAnswer();
}
function renderWrapped(summary) {
  const storyState = loadWrappedStory(localStorage, selectedMonth);
  const completed = storyState.completed;
  const active = completed ? 6 : storyState.active;
  const progress = completed ? 7 : active;
  const eligible = summary.expenseRows;
  const merchantGroups = Object.groupBy ? Object.groupBy(eligible, row => row.description) : eligible.reduce((groups, row) => ((groups[row.description] ??= []).push(row), groups), {});
  const topMerchant = Object.entries(merchantGroups).sort((a, b) => b[1].reduce((n, row) => n - row.amount_cents, 0) - a[1].reduce((n, row) => n - row.amount_cents, 0))[0];
  const dayGroups = eligible.reduce((groups, row) => ((groups[row.date] ??= []).push(row), groups), {});
  const topDay = Object.entries(dayGroups).sort((a, b) => b[1].reduce((n, row) => n - row.amount_cents, 0) - a[1].reduce((n, row) => n - row.amount_cents, 0))[0];
  const priorMonth = months(state.transactions).filter(month => month < selectedMonth).at(-1);
  const prior = priorMonth ? summarize(state.transactions, priorMonth) : null;
  const recurring = Object.entries(merchantGroups).filter(([, rows]) => rows.length > 1).sort((a, b) => b[1].length - a[1].length)[0];
  const dailyHeatmap = buildDailyHeatmap(summary);
  const award = buildWrappedAward(summary);
  const unavailable = message => `<p>${message}</p><p class="small muted">This card needs an approved interaction or additional comparable data. No value was estimated.</p>`;
  const stories = [
    { key: 'at_a_glance', title: `${monthName(selectedMonth)} Money Wrapped`, body: `<p>Welcome to the show. Your month is loaded with <strong>${summary.rows.length}</strong> transaction rows.</p><p class="small muted">Statement coverage is not verified, so this is a reflection on imported activity—not a bank-balance judgment.</p>`, rows: summary.rows },
    { key: 'income_sources', title: 'Income sources', body: summary.incomeRows.length ? `<p>Recorded income for this month is <strong>${money(summary.income)}</strong> across ${summary.incomeRows.length} source row${summary.incomeRows.length === 1 ? '' : 's'}.</p><p class="small muted">This is classified imported activity, not a bank-balance reconciliation.</p>` : unavailable('No classified income is available for this month.'), rows: summary.incomeRows },
    { key: 'top_merchant', title: 'Guess the damage', body: `<p>Make a quick estimate before we reveal the verified number.</p><p class="small muted">Your guess is kept separate from the deterministic calculation.</p>`, rows: eligible },
    { key: 'busiest_day', title: 'Daily activity heatmap', body: `<p>${dailyHeatmap.filter(day => day.valueCents !== null).length} day${dailyHeatmap.filter(day => day.valueCents !== null).length === 1 ? '' : 's'} had classified expense or refund activity.</p><p class="small muted">Blank calendar days mean no classified expense/refund rows. Statement coverage is unverified.</p>`, rows: eligible },
    { key: 'trend', title: 'What If?', body: `<p>Try a simple spending change and see how the monthly picture moves.</p><a class="secondary" href="#whatif">Open What If? <span aria-hidden="true">→</span></a>`, rows: eligible },
    { key: 'award', title: 'Ask Compass', body: `<p>${award ? `Your most active category was <strong>${escape(award.category)}</strong>.` : 'Ask a supported follow-up about this month.'}</p><a class="secondary wrapped-chat-handoff" href="#ask" data-wrapped-action="ask" data-card-key="award" data-insight-context="${escape(monthName(selectedMonth))} Money Wrapped">Ask Compass <span aria-hidden="true">→</span></a>`, rows: eligible },
    { key: 'next_step', title: 'Time in money', body: `<p>Finish with a playful reflection on where your time and money went this month.</p><p class="small muted">Your evidence remains available beneath every reveal.</p>`, rows: eligible }
  ];
  const entryCopy = completed ? 'You’ve completed this month’s seven story cards. Revisit any time.' : 'A seven-card story built from the selected month and its source activity.';
  if ($('#wrapped-entry-copy')) $('#wrapped-entry-copy').textContent = entryCopy;
  if ($('#wrapped-entry-progress')) $('#wrapped-entry-progress').textContent = completed ? 'Complete · 7 of 7' : progress ? `Resume · ${progress} of 7` : 'Not started · 7 cards';
  const story = stories[active];
  $('#wrapped-story').innerHTML = `<section class="wrapped-show" data-wrapped-card="${story.key}" data-narration-source="structured-insight" data-card-key="${story.key}"><div class="show-marquee"><span>✦</span><strong>MONEY WRAPPED</strong><span>✦</span></div><div class="show-stage"><div class="show-host"><img src="./assets/piggy-bank.png" alt="Compass pig host"><span class="show-nameplate">COMPASS</span><p>Your host is ready.</p></div><div class="show-board"><div class="show-round">ROUND ${active + 1} / ${stories.length}</div><div class="show-lights" aria-hidden="true">${Array.from({length: 11}, (_, i) => `<i class="${i % 2 ? 'gold' : ''}"></i>`).join('')}</div>${completed ? `<div class="show-complete"><p class="eyebrow">SHOW COMPLETE</p><h2>You made it through the month.</h2><p>Every reveal used local classified activity and inspectable source rows.</p><button class="secondary" data-wrapped-action="restart">Play again</button></div>` : `<div class="show-question"><p class="eyebrow">${active === 0 ? 'WELCOME TO THE SHOW' : 'THE NEXT REVEAL'} · GROUNDED</p><h2>${story.title}</h2><div class="wrapped-story-copy">${story.body}</div>${evidence(summary, story.rows, 'Inspect source activity')}<div class="wrapped-actions"><a class="secondary wrapped-chat-handoff" href="#ask" data-card-key="${story.key}" data-insight-context="${escape(story.title)} · ${escape(monthName(selectedMonth))}" data-wrapped-progress="${progress}">Ask about this round →</a><a class="secondary" href="#overview">Exit show</a><button class="secondary" data-wrapped-action="skip">Skip card</button><button class="primary" data-wrapped-action="continue">${progress ? 'Next round' : 'Start show'} <span aria-hidden="true">→</span></button></div></div>`}</div><div class="show-player"><div class="avatar-head" aria-hidden="true"><span></span></div><span class="show-nameplate">YOU</span><p>Your guess. Your call.</p></div></div><div class="show-dots" role="progressbar" aria-label="Money Wrapped progress" aria-valuemin="0" aria-valuemax="${stories.length}" aria-valuenow="${progress}">${stories.map((_, i) => `<span class="${i < progress ? 'done' : ''} ${i === active && !completed ? 'current' : ''}">${i + 1}</span>`).join('')}</div></section>`;
}
function renderSpending(summary) {
  $('#spending-period').textContent = monthName(selectedMonth);
  const categories = Object.entries(summary.categories).sort((a, b) => b[1] - a[1]);
  if (!categories.length) { $('#spending').innerHTML = '<p class="no-results">No classified spending in this month.</p>'; return; }
  const top = categories.slice(0, 5);
  if (categories.length > 5) top.push(['Other', categories.slice(5).reduce((s, [, n]) => s + n, 0)]);
  const positiveTotal = top.reduce((s, [, n]) => s + Math.max(0, n), 0);
  let cursor = 0;
  const stops = top.map(([, amount], i) => { const start = cursor; cursor += positiveTotal ? Math.max(0, amount) / positiveTotal * 100 : 0; return `${colors[i]} ${start}% ${cursor}%`; });
  $('#spending').innerHTML = `<div class="spend-layout"><div class="donut" role="img" aria-label="Net expenses ${money(summary.expenses)}. Category values listed alongside." style="background:conic-gradient(${positiveTotal ? stops.join(',') : '#e9eddf 0% 100%'})"><div><small>NET SPENDING</small><strong>${money(summary.expenses)}</strong></div></div><div class="spend-list">${top.map(([category, amount], i) => `<div class="spend-row"><i style="background:${colors[i]}"></i><span>${escape(category)}</span><strong>${money(amount)}</strong></div>`).join('')}</div></div>${categories.some(([, n]) => n < 0) ? '<p class="small muted">Net refund categories are listed but have no positive chart segment.</p>' : ''}`;
}
function renderHistory() {
  const totals = months(state.transactions).map(month => summarize(state.transactions, month));
  const max = Math.max(...totals.map(s => Math.abs(s.surplus)), 1);
  $('#history').innerHTML = totals.map(s => `<div class="history-column ${s.month === selectedMonth ? 'selected' : ''}"><span class="bar-value">${money(s.surplus)}</span><button class="${s.surplus < 0 ? 'negative' : ''}" style="height:${Math.max(3, Math.abs(s.surplus) / max * 112)}px" data-month="${s.month}" aria-label="${monthName(s.month)} surplus ${money(s.surplus)}"></button><small>${monthName(s.month).slice(0, 3)} '${s.month.slice(2, 4)}</small></div>`).join('');
  $('#history-insight').textContent = `${totals.length} imported month${totals.length === 1 ? '' : 's'} in view. Surplus describes classified activity, not the money currently in your account.`;
}
function renderTransactions() {
  if (!selectedMonth) return;
  const search = $('#search').value.trim().toLowerCase(), type = $('#type-filter').value;
  const rows = summarize(state.transactions, selectedMonth).rows.filter(t => (!type || t.type === type) && [t.description, t.account, t.source_transaction_id, t.category].join(' ').toLowerCase().includes(search)).sort((a, b) => b.date.localeCompare(a.date));
  $('#transaction-table').innerHTML = table(rows, true);
}
function renderRent(summary) {
  const candidates = rentCandidates(summary);
  const signature = JSON.stringify([summary.month, candidates.map(t => [t.id, t.amount_cents, t.reviewed])]);
  if ($('#existing-rent').dataset.signature === signature) return;
  $('#existing-rent').dataset.signature = signature;
  const detected = candidates.length === 1 ? -candidates[0].amount_cents : null;
  const value = detected === null ? '' : `${Math.floor(detected / 100)}.${String(detected % 100).padStart(2, '0')}`;
  $('#existing-rent').innerHTML = `<div class="rent-note">${candidates.length === 1 ? `Detected ${money(detected)} from ${escape(candidates[0].description)}. ${candidates[0].reviewed ? 'Classification reviewed.' : 'Rule-classified; please confirm below.'}` : candidates.length > 1 ? `Multiple possible rent charges: ${candidates.map(t => `${escape(t.description)} ${money(-t.amount_cents)}`).join('; ')}. Confirm the total rent already included.` : 'No unambiguous rent charge found. Confirm the rent already included in the selected baseline; do not substitute all Housing spending.'}<label>Existing rent included in baseline ($)<input id="confirmed-rent" inputmode="decimal" value="${value}" placeholder="Enter existing rent"></label><label class="check-label"><input id="confirm-rent" type="checkbox">I confirm this rent is already included in this month's expenses.</label></div>`;
}
function readScenario() {
  const mode = document.querySelector('[name="rent-mode"]:checked').value;
  const existingRent = mode === 'replace' && $('#confirm-rent').checked ? parseMoney($('#confirmed-rent').value) : null;
  return { newRent: parseMoney($('#new-rent').value), mode, existingRent, addedSpending: parseMoney($('#added-spending').value), incomeAdjustment: parseMoney($('#income-adjustment').value) };
}
function renderScenario(summary) {
  const node = $('#scenario-result');
  if (!scenarioInputs || scenarioInputs.month !== selectedMonth) { node.innerHTML = '<section class="card"><p class="eyebrow">YOUR POSSIBLE NEXT CHAPTER</p><h2>See the difference before making a change.</h2><p class="muted small">Choose how the rent applies, confirm your existing rent for replacement mode, then calculate. Every step will be shown here.</p></section>'; return; }
  // Read current inputs so a correction or a changed confirmation cannot leave a stale result.
  try {
    const inputs = readScenario();
    const result = calculateScenario({ baseline: summary.surplus, ...inputs });
    node.innerHTML = `<section class="card"><p class="eyebrow">${escape(monthName(selectedMonth))} BASELINE · ILLUSTRATIVE</p><h2>Projected monthly surplus</h2><div class="result-amount ${result.projected < 0 ? 'negative-text' : ''}">${money(result.projected)}</div><p class="result-change">${money(result.change)} change from your historical baseline</p>${result.projected < 0 ? '<p class="quality-warning">This scenario has a monthly shortfall: expenses exceed income.</p>' : ''}${inputs.mode === 'additional' ? '<p class="quality-warning">Additional mode keeps existing rent and adds the full proposed payment. Both rents count.</p>' : ''}<div class="formula-row"><span>Verified income</span><strong>${money(summary.income)}</strong></div><div class="formula-row"><span>Net expenses</span><strong>${money(summary.expenses)}</strong></div><div class="formula-row"><span>Baseline surplus</span><strong>${money(summary.surplus)}</strong></div><div class="formula-row"><span>Income change</span><strong>${money(inputs.incomeAdjustment)}</strong></div><div class="formula-row"><span>Added spending (subtract)</span><strong>${money(inputs.addedSpending)}</strong></div><div class="formula-row"><span>Rent delta (subtract)</span><strong>${money(result.rentDelta)}</strong></div><p class="small muted">${inputs.mode === 'replace' ? `Replacement rent delta: ${money(inputs.newRent)} − ${money(inputs.existingRent)} confirmed existing rent.` : `Additional rent delta: ${money(inputs.newRent)}.`}<br>Projected = ${money(summary.surplus)} + (${money(inputs.incomeAdjustment)}) − (${money(inputs.addedSpending)}) − (${money(result.rentDelta)}).</p><div class="six-month"><p>SIX MONTHS · STATIC EXTRAPOLATION</p><strong>${money(result.sixMonths)}</strong><p class="small">6 × ${money(result.projected)}. Repeats this month; not a starting cash balance. Historical activity may be atypical.</p></div>${evidence(summary, [...summary.incomeRows, ...summary.expenseRows], 'Inspect baseline source rows')}</section>`;
  } catch (error) { node.innerHTML = `<section class="card"><h2>Confirm your assumptions</h2><p class="modal-message" role="alert">${escape(error.message)}</p></section>`; }
}
function renderAnswer() {
  const node = $('#answer');
  if (!currentAnswer) { $('#chat-empty').hidden = false; node.innerHTML = ''; return; }
  $('#chat-empty').hidden = true;
  const tone = $('#chat-tone').value;
  const userBubble = `<article class="chat-message user-message"><span class="message-label">You</span><p>${escape(currentAnswer.question)}</p></article>`;
  if (answerState === 'loading') {
    $('#chat-local-badge').textContent = '⌂ Deterministic tool routing · checking';
    node.innerHTML = `${userBubble}<article class="chat-message assistant-message" aria-busy="true"><span class="message-label">Compass <span class="local-ai-badge">⌂ Local</span></span><p class="chat-loading">Checking supported calculations and source rows…</p></article>`;
    return;
  }
  try {
    const result = askQuestion(state.transactions, currentAnswer.question, currentAnswer.month);
    const intros = {
      gentle: `${TONE_TEMPLATES.gentle[0]} Here’s the verified calculation.`,
      direct: 'Source row calculation:',
      roast: `${TONE_TEMPLATES.roast[0]} The verified calculation is below.`,
      dry: `${TONE_TEMPLATES.dry[0]} The verified calculation is below.`,
      brutal: `${TONE_TEMPLATES.brutal[0]} The verified calculation is below.`
    };
    node.innerHTML = `${userBubble}<article class="chat-message assistant-message" data-routing="deterministic-tool"><span class="message-label">Compass <span class="local-ai-badge">⌂ Deterministic tool + local wording</span></span><p>${intros[tone]}</p><div class="answer-value">${money(result.amount)}</div><p class="small muted">${escape(result.calculation)} = ${money(result.amount)}</p><p class="small muted">Filters: ${escape(result.month)}; classified transaction types only. Transfers and unknowns are excluded.</p><span class="evidence-chip-label">Coverage and evidence</span>${warnings(result.summary)}${evidence(result.summary, result.rows, `Source rows · ${result.rows.length}`)}<p class="small local-disclosure">Route: deterministic calculation. Tone changes wording only; the amount and evidence are unchanged.</p></article>`;
    $('#chat-local-badge').textContent = '⌂ Deterministic tools · local wording';
  } catch (error) {
    const failure = describeToolError(error);
    const fields = failure.locations.length
      ? `<p class="small error-fields">Check: ${failure.locations.map(escape).join(', ')}</p>` : '';
    node.innerHTML = `${userBubble}<article class="chat-message assistant-message chat-error" role="alert" data-error-code="${escape(failure.code)}"><span class="message-label">Compass · ${escape(failure.title)}</span><p>${escape(failure.message)}</p>${fields}<p class="small">${escape(failure.recovery)}</p><p class="small">No amount was estimated or displayed.</p></article>`;
    $('#chat-local-badge').textContent = '⌂ Fallback · no result generated';
  }
}

async function loadDemo() {
  const buttons = [$('#demo-button'), $('#load-demo')]; buttons.forEach(b => b.disabled = true);
  buttons.forEach(b => b.setAttribute('aria-busy', 'true'));
  notice('Loading fictional demo statements…');
  try {
    const original = state;
    let next = state; let added = 0;
    for (const name of ['synthetic_checking_2026_Jan-Jun.csv', 'synthetic_savings_2026_Jan-Jun.csv']) {
      const response = await fetch(new URL(`./demo/${name}`, import.meta.url));
      if (!response.ok) throw new Error('Demo files could not be loaded. Check your connection and try again.');
      const result = await importCSV(next, await response.text(), name); next = result.state; added += result.added;
      next = { ...next, imports: next.imports.map(i => i.filename === name ? { ...i, fictional_demo: true } : i) };
    }
    if (state !== original) throw new Error('Workspace changed while the demo was loading. Try loading it again; your latest changes were kept.');
    commit(next); selectedMonth = '2026-05'; render();
    notice(added ? `Loaded ${added} fictional transactions. Select a month to explore; original data and corrections stay in this browser.` : 'The fictional statements are already loaded. Existing corrections were kept.');
  } catch (error) { notice(error.message, true); }
  finally { buttons.forEach(b => { b.disabled = false; b.removeAttribute('aria-busy'); }); }
}
$('#demo-button').onclick = loadDemo; $('#load-demo').onclick = loadDemo;
$('#wrapped-empty-import').onclick = openImport;
$('#wrapped-empty-demo').onclick = loadDemo;
$('#wrapped-story').addEventListener('click', event => {
  const action = event.target.closest('[data-wrapped-action]')?.dataset.wrappedAction;
  if (!action || !selectedMonth) return;
  const current = loadWrappedStory(localStorage, selectedMonth);
  try {
    if (action === 'ask') return;
    if (action === 'restart') {
      saveWrappedStory(localStorage, selectedMonth, { active: 0, seen: [true, false, false, false, false, false, false], completed: false });
    } else {
      const nextActive = Math.min(6, current.active + 1);
      const seen = current.seen.map((seen, index) => seen || index === nextActive);
      saveWrappedStory(localStorage, selectedMonth, { active: nextActive, seen, completed: current.completed || (current.active === 6 && action === 'continue') });
    }
    render();
    // Keep keyboard and assistive-technology users at the updated story control.
    $('#wrapped-story [data-wrapped-action]')?.focus();
  }
  catch { notice('Wrapped progress could not be saved in this browser. Your statement data is unchanged.', true); }
});
$('#wrapped-story').addEventListener('click', event => {
  const handoff = event.target.closest('.wrapped-chat-handoff');
  if (!handoff) return;
  try { localStorage.setItem(WRAPPED_CONTEXT_KEY, JSON.stringify({ cardKey: handoff.dataset.cardKey, context: handoff.dataset.insightContext, month: selectedMonth, progress: Number(handoff.dataset.wrappedProgress || 0) })); $('#wrapped-story [data-wrapped-action="ask"]')?.focus(); } catch { /* chat remains usable without persistence */ }
});
function openImport() {
  showModal('Import a CSV statement', '<p>Use fictional statements for this public prototype. Selected file contents are processed in your browser and saved here; they are not uploaded.</p><p>Required header: <code>date,description,amount,account,transaction_id</code></p><p>Dates: YYYY-MM-DD. Amounts: signed decimals (positive inflow, negative outflow). Leave transaction_id cells blank only when the source has no IDs. Imports are atomic: a rejected row means no rows are added.</p><p>Overlapping files and conflicting IDs are blocked for manual source review.</p><button class="primary" id="choose-file">Choose CSV file →</button><p id="import-message" class="modal-message" role="status"></p>');
  $('#choose-file').onclick = () => $('#file-input').click();
}
$('#import-button').onclick = openImport; $('#empty-import').onclick = openImport;
$('#file-input').onchange = async event => {
  const file = event.target.files[0]; if (!file) return;
  const button = $('#choose-file');
  if (button) { button.disabled = true; button.setAttribute('aria-busy', 'true'); }
  const message = $('#import-message');
  if (message) { message.setAttribute('role', 'status'); message.textContent = 'Importing statement…'; }
  try {
    if (file.size > 5 * 1024 * 1024) throw new Error('Choose a CSV smaller than 5 MB for this browser-storage prototype.');
    const text = new TextDecoder('utf-8', { fatal: true }).decode(await file.arrayBuffer());
    const original = state;
    const result = await importCSV(original, text, file.name);
    if (state !== original) throw new Error('Workspace changed during this import. Try again; your latest changes were kept.');
    commit(result.state); render(); $('#modal').close(); notice(result.message);
  } catch (error) {
    if (message) {
      message.setAttribute('role', 'alert');
      message.textContent = error instanceof TypeError ? 'Could not decode this file as UTF-8. Save it as a UTF-8 CSV and try again.' : error.message;
    } else notice(error.message, true);
  }
  finally { event.target.value = ''; if (button) { button.disabled = false; button.removeAttribute('aria-busy'); } }
};
document.addEventListener('click', event => {
  const edit = event.target.closest('[data-edit]');
  if (edit) openEdit(edit.dataset.edit);
  const metric = event.target.closest('[data-metric]');
  if (metric) {
    const s = summarize(state.transactions, selectedMonth);
    const rows = metric.dataset.metric === 'income' ? s.incomeRows : metric.dataset.metric === 'expenses' ? s.expenseRows : [...s.incomeRows, ...s.expenseRows];
    showModal(`${monthName(selectedMonth)} · ${metric.dataset.metric}`, `<p>${money(s.income)} income − ${money(s.expenses)} net expenses = ${money(s.surplus)} verified surplus.</p>${warnings(s)}${table(rows)}`);
  }
  const month = event.target.closest('[data-month]');
  if (month) { selectedMonth = month.dataset.month; currentAnswer = null; $('#answer').innerHTML = ''; render(); }
});
function openEdit(id) {
  const raw = state.transactions.find(t => t.id === id); if (!raw) return;
  const t = effective(raw);
  showModal('Review classification', `<p><strong>${escape(t.description)}</strong><br>${escape(t.date)} · ${escape(t.account)} · ${money(t.amount_cents)}</p><form id="edit-form"><label>Transaction type<select id="edit-type">${TYPES.map(x => `<option ${x === t.type ? 'selected' : ''}>${x}</option>`).join('')}</select></label><label>Category<input id="edit-category" list="categories" value="${escape(t.category)}" required maxlength="80"><datalist id="categories">${CATEGORIES.map(x => `<option value="${escape(x)}">`).join('')}</datalist></label><p class="small muted">Rule: ${escape(raw.rule)}<br>Predicted: ${escape(raw.predicted_type)} / ${escape(raw.predicted_category)}. Overrides are stored separately from original values.</p><div id="edit-message" class="modal-message" role="alert"></div><div class="modal-actions"><button class="primary" type="submit">Save and mark reviewed</button><button class="secondary" type="button" id="reset-classification">Restore rule classification</button></div></form><details><summary class="small">Inspect immutable original source row</summary><pre>${escape(JSON.stringify(raw.original_row_json, null, 2))}</pre><p class="small muted">Source row ${raw.source_row_number} · Import SHA-256: ${escape(raw.import_id)}</p></details>`);
  $('#edit-form').onsubmit = event => { event.preventDefault(); saveEdit(false); };
  $('#reset-classification').onclick = () => saveEdit(true);
  function saveEdit(reset) {
    try {
      commit(correctTransaction(state, id, reset ? raw.predicted_type : $('#edit-type').value, reset ? raw.predicted_category : $('#edit-category').value, reset));
      // A changed baseline must be explicitly reconfirmed before another replacement result.
      $('#existing-rent').dataset.signature = '';
      render(); $('#modal').close(); notice(reset ? 'Rule classification restored. All totals recalculated.' : 'Classification saved. All totals and answers recalculated; source values preserved.');
    } catch (error) { $('#edit-message').textContent = error.message; }
  }
}
$('#month').onchange = event => { selectedMonth = event.target.value; currentAnswer = null; answerState = 'idle'; $('#answer').innerHTML = ''; render(); };
$('#search').oninput = renderTransactions; $('#type-filter').onchange = renderTransactions;
$('#scenario-form').onsubmit = event => { event.preventDefault(); scenarioInputs = { month: selectedMonth }; renderScenario(summarize(state.transactions, selectedMonth)); };
$('#scenario-form').addEventListener('input', () => { if (scenarioInputs) renderScenario(summarize(state.transactions, selectedMonth)); });
$('#scenario-form').addEventListener('change', () => { if (scenarioInputs) renderScenario(summarize(state.transactions, selectedMonth)); });
const examples = ['How much did I earn?', 'What were my expenses?', 'How much did I spend on restaurants?', 'What were my five largest expenses?', 'What was my surplus?'];
$('#examples').innerHTML = examples.map((q, i) => `<button type="button" data-question="${i}">${['Income', 'Expenses', 'Restaurants', 'Largest expenses', 'Surplus'][i]} ↗</button>`).join('');
$('#examples').onclick = event => { const b = event.target.closest('[data-question]'); if (b) { $('#question').value = examples[Number(b.dataset.question)]; $('#ask-form').requestSubmit(); } };
$('#ask-form').onsubmit = async event => {
  event.preventDefault();
  currentAnswer = { question: $('#question').value, month: selectedMonth };
  answerState = 'loading';
  setPigState('listening', 'listening');
  const submit = $('#ask-submit'); submit.disabled = true; submit.setAttribute('aria-busy', 'true');
  renderAnswer();
  await new Promise(resolve => requestAnimationFrame(resolve));
  answerState = 'complete';
  setPigState('reveal', 'calculation ready');
  renderAnswer();
  submit.disabled = false; submit.removeAttribute('aria-busy');
};
try { const savedTone = localStorage.getItem(TONE_STORAGE_KEY); if (['gentle', 'direct', 'roast', 'dry', 'brutal'].includes(savedTone)) $('#chat-tone').value = savedTone; } catch { /* use Gentle default */ }
$('#chat-tone').onchange = () => { try { localStorage.setItem(TONE_STORAGE_KEY, $('#chat-tone').value); } catch { /* preserve current session */ } if (answerState === 'complete' && currentAnswer) renderAnswer(); };
$('#confessional-save').onclick = () => {
  const text = $('#confessional-text').value.trim(), status = $('#confessional-status');
  if (!text) { status.textContent = 'Write a note first, or leave it blank.'; return; }
  if (!$('#confessional-consent').checked) { status.textContent = 'Check consent before saving this note.'; return; }
  try { localStorage.setItem(CONFESSIONAL_STORAGE_KEY, JSON.stringify({ text, consented: true, savedAt: new Date().toISOString() })); status.textContent = 'Saved as optional context only. It is not evidence and does not affect totals.'; }
  catch { status.textContent = 'Could not save optional context in this browser.'; }
};
$('#confessional-forget').onclick = () => {
  try { localStorage.removeItem(CONFESSIONAL_STORAGE_KEY); $('#confessional-text').value = ''; $('#confessional-consent').checked = false; $('#confessional-status').textContent = 'Optional context forgotten.'; }
  catch { $('#confessional-status').textContent = 'Could not forget optional context in this browser.'; }
};
function showPrivacy() {
  showModal('About your browser workspace', '<p>Compass Alpha is an experimental financial prototype. Use the bundled fictional data for demonstrations. It is not security-audited or a source of financial advice.</p><p>The app downloads static files and optional fictional CSVs from its host. Selected CSV contents, classifications, and calculations stay in browser localStorage. There are no cloud models, analytics, or statement uploads.</p><p>Browser storage is not encrypted by Compass, may be cleared by the browser, and is separate for each browser profile and site origin. Other scripts on the same origin may have access to it. Do not treat it as a secure financial vault.</p><p>There is no opening balance in the demo statements, so surplus is not available cash or an account balance. Month coverage cannot be established from transaction dates alone.</p><p>GitHub Pages replaces the planned Python server. SQLite, Ollama, PDF parsing, automatic bank sync, and arbitrary CSV column mapping are deferred.</p><button class="secondary" id="privacy-clear">Clear Compass data</button>');
  $('#privacy-clear').onclick = confirmClear;
}
function confirmClear() {
  showModal('Clear this browser workspace?', '<p>This removes Compass imports, original rows, and saved classification corrections from this browser. Bundled fictional demo files remain available. Other apps and browser data are unaffected.</p><form id="clear-form"><label class="check-label"><input type="checkbox" required>I understand my saved Compass data will be deleted.</label><button type="submit" class="primary danger">Delete Compass data</button><p id="clear-message" class="modal-message" role="alert"></p></form>');
  $('#clear-form').onsubmit = event => {
    event.preventDefault();
    try { state = clearState(localStorage); storageProblem = ''; selectedMonth = ''; scenarioInputs = null; currentAnswer = null; $('#answer').innerHTML = ''; render(); $('#modal').close(); notice('Compass data deleted from this browser. You can start again with fictional demo data.'); }
    catch { $('#clear-message').textContent = 'Browser storage is unavailable. Enable storage access before trying again.'; }
  };
}
$('#privacy-button').onclick = showPrivacy; $('#clear-button').onclick = confirmClear;
$('#mobile-privacy').onclick = showPrivacy; $('#mobile-clear').onclick = confirmClear;
window.addEventListener('hashchange', render);
window.addEventListener('storage', event => { if (event.key === 'compass:alpha:1' || event.key === null) { try { state = loadState(localStorage); storageProblem = ''; render(); notice('Workspace refreshed from another tab.'); } catch { storageProblem = 'Saved data changed in another tab and could not be loaded. Reload or clear Compass data before continuing.'; notice(storageProblem, true); } } });
render(); if (storageProblem) notice(storageProblem, true);
