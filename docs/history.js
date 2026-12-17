// Ticket 23 - CMP-1128-D2-03: layout of the "bigger picture" surplus bars. No browser needed, so Node can test it.
import { summarize, months } from './engine.js';

const PLOT_HEIGHT = 96; // px, shared by the space above and below the $0 line

const index = month => Number(month.slice(0, 4)) * 12 + Number(month.slice(5, 7));

// One entry per imported month, oldest first, plus one "missing" entry for each run of absent months.
// barTop and barHeight are px inside the plot; every bar starts at zeroTop and points up only when positive.
export function historyColumns(transactions) {
  const totals = months(transactions).map(month => ({ month, cents: summarize(transactions, month).surplus }));
  const high = Math.max(0, ...totals.map(t => t.cents));
  const low = Math.min(0, ...totals.map(t => t.cents));
  const px = cents => cents / Math.max(high - low, 1) * PLOT_HEIGHT;
  const zeroTop = high === low ? PLOT_HEIGHT : px(high);
  const columns = [];
  totals.forEach(({ month, cents }, i) => {
    const missing = i ? index(month) - index(totals[i - 1].month) - 1 : 0;
    if (missing) columns.push({ missing });
    columns.push({ month, cents, barTop: zeroTop - px(Math.max(cents, 0)), barHeight: px(Math.abs(cents)) });
  });
  return { plotHeight: PLOT_HEIGHT, zeroTop, columns };
}
