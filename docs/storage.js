import { emptyState, TYPES, months, summarize } from './engine.js';
export const STORAGE_KEY = 'compass:alpha:1';
export const WRAPPED_PROGRESS_KEY = 'compass:wrapped-progress:1';
export const WRAPPED_STORY_KEY = 'compass:wrapped-story:1';
export const WRAPPED_GUESS_KEY = 'compass:wrapped-guess:1';
export const WRAPPED_CARD_COUNT = 7;
const initialWrappedStory = () => ({ active: 0, seen: [true, false, false, false, false, false, false], completed: false });
function validWrappedStory(value) {
  return value && Number.isInteger(value.active) && value.active >= 0 && value.active < WRAPPED_CARD_COUNT
    && Array.isArray(value.seen) && value.seen.length === WRAPPED_CARD_COUNT
    && value.seen.every(item => typeof item === 'boolean') && value.seen[value.active] === true
    && typeof value.completed === 'boolean'
    && (!value.completed || (value.active === WRAPPED_CARD_COUNT - 1 && value.seen.every(Boolean)));
}
export function loadWrappedStory(storage, month) {
  if (!/^\d{4}-(0[1-9]|1[0-2])$/.test(month)) return initialWrappedStory();
  try {
    const record = JSON.parse(storage.getItem(WRAPPED_STORY_KEY) || '{}')[month];
    return validWrappedStory(record) ? { ...record, seen: [...record.seen] } : initialWrappedStory();
  } catch { return initialWrappedStory(); }
}
export function saveWrappedStory(storage, month, story) {
  if (!/^\d{4}-(0[1-9]|1[0-2])$/.test(month) || !validWrappedStory(story)) throw new Error('Invalid Wrapped story state.');
  let records = {};
  try { records = JSON.parse(storage.getItem(WRAPPED_STORY_KEY) || '{}'); } catch { /* replace invalid navigation data only */ }
  if (!records || typeof records !== 'object' || Array.isArray(records)) records = {};
  records[month] = story;
  storage.setItem(WRAPPED_STORY_KEY, JSON.stringify(records));
}
export function loadWrappedGuess(storage, month) {
  if (!/^\d{4}-(0[1-9]|1[0-2])$/.test(month)) return null;
  try {
    const guesses = JSON.parse(storage.getItem(WRAPPED_GUESS_KEY) || '{}');
    const value = guesses?.[month];
    return Number.isSafeInteger(value) ? value : null;
  } catch { return null; }
}
export function saveWrappedGuess(storage, month, cents) {
  if (!/^\d{4}-(0[1-9]|1[0-2])$/.test(month) || !Number.isSafeInteger(cents)) throw new Error('Invalid Wrapped guess.');
  let guesses = {};
  try { guesses = JSON.parse(storage.getItem(WRAPPED_GUESS_KEY) || '{}'); } catch { /* replace invalid guess data only */ }
  if (!guesses || typeof guesses !== 'object' || Array.isArray(guesses)) guesses = {};
  guesses[month] = cents;
  storage.setItem(WRAPPED_GUESS_KEY, JSON.stringify(guesses));
}
export function loadWrappedProgress(storage, month) {
  try {
    const progress = JSON.parse(storage.getItem(WRAPPED_PROGRESS_KEY) || '{}');
    const index = progress[month];
    return Number.isInteger(index) && index >= 0 && index <= 3 ? index : 0;
  } catch { return 0; }
}
export function saveWrappedProgress(storage, month, index) {
  if (!/^\d{4}-(0[1-9]|1[0-2])$/.test(month) || !Number.isInteger(index) || index < 0 || index > 3) throw new Error('Invalid Wrapped progress.');
  let progress = {};
  try { progress = JSON.parse(storage.getItem(WRAPPED_PROGRESS_KEY) || '{}'); } catch { /* replace invalid progress with a clean value */ }
  progress[month] = index;
  storage.setItem(WRAPPED_PROGRESS_KEY, JSON.stringify(progress));
}
export function loadState(storage) {
  const raw = storage.getItem(STORAGE_KEY);
  if (!raw) return emptyState();
  const state = JSON.parse(raw);
  if (state.version !== 1 || !Array.isArray(state.imports) || !Array.isArray(state.transactions)) throw new Error('Saved data has an unsupported format. Clear Compass data to start again.');
  const imports = new Set(state.imports.map(i => i.id));
  const ids = new Set();
  for (const i of state.imports) {
    if (typeof i.id !== 'string' || typeof i.filename !== 'string' || typeof i.digest !== 'string') throw new Error('Invalid saved import.');
  }
  for (const t of state.transactions) {
    if (typeof t.id !== 'string' || ids.has(t.id) || !imports.has(t.import_id) || !/^\d{4}-\d{2}-\d{2}$/.test(t.date) || typeof t.description !== 'string' || typeof t.account !== 'string' || !Number.isSafeInteger(t.amount_cents) || !TYPES.includes(t.predicted_type) || typeof t.predicted_category !== 'string' || (t.corrected_type !== null && !TYPES.includes(t.corrected_type)) || (t.corrected_category !== null && typeof t.corrected_category !== 'string') || !t.original_row_json) throw new Error('Invalid saved transaction.');
    ids.add(t.id);
  }
  for (const month of months(state.transactions)) summarize(state.transactions, month);
  return state;
}
export function saveState(storage, state) {
  // setItem is atomic. Failure leaves the previous saved value untouched.
  storage.setItem(STORAGE_KEY, JSON.stringify(state));
  return state;
}
export function clearState(storage) {
  storage.removeItem(STORAGE_KEY);
  storage.removeItem(WRAPPED_PROGRESS_KEY);
  storage.removeItem(WRAPPED_STORY_KEY);
  storage.removeItem(WRAPPED_GUESS_KEY);
  return emptyState();
}
