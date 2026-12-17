// Ticket 21 - CMP-1126-D2-05: loads the results files and fills in benchmark.html.
import { renderPage } from './benchmark-render.mjs';

const FILES = {
  benchmark: './data/benchmark_results.json',
  ablation: './data/ablation_results.json',
  checks: './data/release_checks.json',
  robustness: './data/robustness_results.json',
};

// A file that fails to load becomes null, which the page shows as "Results unavailable".
async function load(url) {
  try {
    const response = await fetch(url, { cache: 'no-store' });
    return response.ok ? await response.json() : null;
  } catch {
    return null;
  }
}

const names = Object.keys(FILES);
const loaded = await Promise.all(names.map(name => load(FILES[name])));
const sections = renderPage(Object.fromEntries(names.map((name, i) => [name, loaded[i]])));
for (const [id, html] of Object.entries(sections)) document.getElementById(id).innerHTML = html;
