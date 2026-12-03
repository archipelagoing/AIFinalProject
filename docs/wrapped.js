/** Source-backed helpers shared by the seven-card Wrapped browser flow. */

function requireCents(value, label) {
  if (!Number.isSafeInteger(value)) throw new TypeError(`${label} must be exact integer cents.`);
  return value;
}

export function compareGuess(guessCents, actualCents) {
  requireCents(guessCents, 'Guess');
  requireCents(actualCents, 'Actual');
  const difference = BigInt(actualCents) - BigInt(guessCents);
  const absolute = difference < 0n ? -difference : difference;
  const whole = absolute / 100n;
  const fraction = String(absolute % 100n).padStart(2, '0');
  const formatted = `${difference < 0n ? '−' : ''}$${whole.toLocaleString('en-US')}.${fraction}`;
  return {
    differenceCents: difference.toString(),
    absoluteDifference: formatted,
    direction: difference === 0n ? 'matched' : difference > 0n ? 'under' : 'over',
  };
}

export function buildWrappedAward(summary) {
  const groups = new Map();
  for (const row of summary.expenseRows) {
    if (!['expense', 'refund'].includes(row.type)) continue;
    const group = groups.get(row.category) ?? { category: row.category, rows: [], netCents: 0 };
    group.rows.push(row);
    group.netCents = requireCents(group.netCents - row.amount_cents, 'Category total');
    groups.set(row.category, group);
  }
  const ranked = [...groups.values()].sort((a, b) =>
    b.rows.length - a.rows.length || b.netCents - a.netCents || a.category.localeCompare(b.category));
  if (!ranked.length) return null;
  const winner = ranked[0];
  return {
    title: 'Most active category',
    category: winner.category,
    count: winner.rows.length,
    metric: 'classified expense and refund rows',
    rows: winner.rows,
  };
}

export function buildDailyHeatmap(summary) {
  const [year, month] = summary.month.split('-').map(Number);
  if (!Number.isInteger(year) || !Number.isInteger(month) || month < 1 || month > 12) {
    throw new TypeError('Wrapped month must use YYYY-MM format.');
  }
  const finalDay = new Date(Date.UTC(year, month, 0)).getUTCDate();
  const byDay = new Map();
  for (const row of summary.expenseRows) {
    if (!['expense', 'refund'].includes(row.type)) continue;
    const day = row.date.slice(-2);
    const value = byDay.get(day) ?? { netCents: 0, rows: [] };
    value.netCents = requireCents(value.netCents - row.amount_cents, 'Daily total');
    value.rows.push(row);
    byDay.set(day, value);
  }
  return Array.from({ length: finalDay }, (_, index) => {
    const day = String(index + 1).padStart(2, '0');
    const activity = byDay.get(day);
    return {
      date: `${summary.month}-${day}`,
      day: index + 1,
      valueCents: activity ? activity.netCents : null,
      count: activity?.rows.length ?? 0,
      rows: activity?.rows ?? [],
    };
  });
}

export function formatGuessInput(cents) {
  requireCents(cents, 'Guess');
  const value = Math.abs(cents);
  return `${cents < 0 ? '-' : ''}${Math.floor(value / 100)}.${String(value % 100).padStart(2, '0')}`;
}
