import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';

const css = await readFile(new URL('../docs/styles.css', import.meta.url), 'utf8');
const contrastReport = JSON.parse(await readFile(new URL('../docs/design-system-contrast.json', import.meta.url), 'utf8'));

function tokensFrom(block) {
  return Object.fromEntries([...block.matchAll(/--(compass-[\w-]+):\s*(#[\da-f]{6})/gi)].map(([, name, value]) => [`--${name}`, value]));
}

function contrast(foreground, background) {
  const luminance = color => {
    const channels = [1, 3, 5].map(index => parseInt(color.slice(index, index + 2), 16) / 255)
      .map(value => value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4);
    return channels[0] * 0.2126 + channels[1] * 0.7152 + channels[2] * 0.0722;
  };
  const [lighter, darker] = [luminance(foreground), luminance(background)].sort((a, b) => b - a);
  return (lighter + 0.05) / (darker + 0.05);
}

const tokenStart = css.indexOf('/* Compass design tokens;');
const darkStart = css.indexOf('@media (prefers-color-scheme: dark)', tokenStart);
const lightTokens = tokensFrom(css.slice(tokenStart, darkStart));
const darkBlock = css.slice(darkStart).match(/:root\s*\{([^}]+)\}/)?.[1];
assert.ok(darkBlock, 'dark color-scheme token block exists');
const darkTokens = tokensFrom(darkBlock);

test('light and dark semantic text pairs meet WCAG AA contrast', () => {
  const pairs = [
    ['primaryTextOnSurface', 'compass-ink', 'compass-surface'],
    ['mutedTextOnSurface', 'compass-muted', 'compass-surface'],
    ['actionTextOnAction', 'compass-action-ink', 'compass-action'],
    ['brandTextOnSoftBrand', 'compass-brand', 'compass-brand-soft'],
    ['warningTextOnWarningSurface', 'compass-warning', 'compass-warning-surface'],
    ['errorTextOnErrorSurface', 'compass-danger', 'compass-danger-surface'],
    ['focusRingOnCanvas', 'compass-focus', 'compass-canvas']
  ];

  for (const [theme, tokens] of [['light', lightTokens], ['dark', darkTokens]]) {
    for (const [reportName, foreground, background] of pairs) {
      assert.ok(tokens[`--${foreground}`], `${theme} ${foreground} token exists`);
      assert.ok(tokens[`--${background}`], `${theme} ${background} token exists`);
      const ratio = contrast(tokens[`--${foreground}`], tokens[`--${background}`]);
      assert.ok(
        ratio >= 4.5,
        `${theme} ${foreground} on ${background} meets 4.5:1`
      );
      assert.ok(Math.abs(contrastReport.results[theme][reportName].ratio - ratio) < 0.01, `${theme} ${reportName} audit matches token colors`);
    }
  }
  assert.equal(contrastReport.standard, 'WCAG 2.2 AA');
  assert.equal(contrastReport.normalTextMinimum, 4.5);
});

test('design system honors reduced-motion preference and documents coverage limits', async () => {
  assert.match(css, /@media\s*\(prefers-reduced-motion:\s*reduce\)/);
  const html = await readFile(new URL('../docs/index.html', import.meta.url), 'utf8');
  assert.match(html, /Statement coverage is not verified/);
  assert.match(html, /not a bank-balance reconciliation/);
});

test('chat shell exposes tone, local routing, empty/loading/error and evidence states', async () => {
  const html = await readFile(new URL('../docs/index.html', import.meta.url), 'utf8');
  const js = await readFile(new URL('../docs/app.js', import.meta.url), 'utf8');
  const storage = await readFile(new URL('../docs/storage.js', import.meta.url), 'utf8');
  const wrapped = await readFile(new URL('../docs/wrapped.js', import.meta.url), 'utf8');
  assert.match(html, /id="chat-tone"/);
  assert.match(html, /value="gentle"/);
  assert.match(html, /value="roast"/);
  assert.match(html, /value="dry"/);
  assert.match(html, /value="brutal"/);
  assert.match(html, /id="chat-local-badge"/);
  assert.match(html, /id="chat-empty"/);
  assert.match(html, /id="answer" class="chat-thread" aria-live="polite"/);
  assert.match(js, /answerState === 'loading'/);
  assert.match(js, /role="alert"/);
  assert.match(js, /Local AI off · deterministic/);
  assert.match(js, /Source rows · \$\{result\.rows\.length\}/);
  assert.match(html, /Processing disclosure/);
  assert.match(js, /Deterministic tool \+ local wording/);
  assert.match(js, /Fallback · no result generated/);
  assert.match(html, /id="wrapped-context"/);
  assert.match(js, /WRAPPED_CONTEXT_KEY/);
  assert.match(js, /data-wrapped-progress/);
  assert.match(css, /\.user-message/);
  assert.match(css, /\.assistant-message/);
  assert.match(css, /@media \(max-width:600px\)[\s\S]*\.chat-message/);
});

test('Wrapped entry and story expose empty, progress, resume, and source evidence states', async () => {
  const html = await readFile(new URL('../docs/index.html', import.meta.url), 'utf8');
  const js = await readFile(new URL('../docs/app.js', import.meta.url), 'utf8');
  const storage = await readFile(new URL('../docs/storage.js', import.meta.url), 'utf8');
  const wrapped = await readFile(new URL('../docs/wrapped.js', import.meta.url), 'utf8');
  assert.match(html, /href="#wrapped" data-page="wrapped"/);
  assert.match(html, /id="wrapped-entry-progress"/);
  assert.match(html, /id="wrapped-empty"/);
  assert.match(html, /id="view-wrapped"/);
  assert.match(js, /loadWrappedStory\(localStorage, selectedMonth\)/);
  assert.match(storage, /WRAPPED_CARD_COUNT = 7/);
  assert.match(js, /data-wrapped-card/);
  assert.match(js, /data-wrapped-action="skip"/);
  assert.match(js, /Income sources/);
  assert.match(js, /Daily activity heatmap/);
  assert.match(js, /Make a quick estimate/);
  assert.match(wrapped, /Most active category/);
  assert.match(js, /buildDailyHeatmap/);
  assert.match(js, /blank calendar days mean no classified expense\/refund rows/i);
  assert.match(js, /Statement coverage is unverified/);
  assert.match(js, /evidence\(summary, story\.rows, 'Inspect source activity'\)/);
  assert.match(js, /Keep keyboard and assistive-technology users at the updated story control/);
  assert.ok(js.includes('[data-wrapped-action="ask"]\')?.focus()'));
  assert.match(js, /Your statement data is unchanged/);
  assert.match(js, /wrapped-chat-handoff/);
  assert.match(css, /@media\(max-width:600px\)[\s\S]*\.sidebar nav\{display:grid;grid-template-columns:repeat\(3,minmax\(0,1fr\)\)/);
});
