// Ticket 23 - CMP-1128-D2-03: opens an installed Edge or Chrome and drives it over its debugging port.
// Uses only Node (22+), so the audit adds no package. The browser gets its own temporary profile.
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { existsSync, mkdtempSync, rmSync } from 'node:fs';
import { readFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { extname, join, normalize, sep } from 'node:path';

const CANDIDATES = [
  process.env.AUDIT_BROWSER,
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
  '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
];
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css',
  '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.csv': 'text/csv' };
export const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

export async function serve(folder) {
  const server = createServer(async (request, response) => {
    const path = normalize(join(folder, decodeURIComponent(new URL(request.url, 'http://x').pathname)));
    try {
      if (!path.startsWith(folder + sep)) throw new Error('outside folder');
      const body = await readFile(path);
      response.writeHead(200, { 'content-type': TYPES[extname(path)] ?? 'application/octet-stream' }).end(body);
    } catch { response.writeHead(404).end(); }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  return { url: `http://127.0.0.1:${server.address().port}`, close: () => server.close() };
}

export async function openBrowser({ width = 1280, height = 900 } = {}) {
  const program = CANDIDATES.find(path => path && existsSync(path));
  if (!program) throw new Error('No Edge or Chrome found. Set AUDIT_BROWSER to the browser program.');
  const profile = mkdtempSync(join(tmpdir(), 'compass-audit-'));
  const child = spawn(program, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`,
    '--no-first-run', '--disable-gpu', '--disable-extensions', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
  const address = await new Promise((resolve, reject) => {
    let log = '';
    const timer = setTimeout(() => reject(new Error('The browser did not start in 30 seconds.')), 30000);
    child.stderr.on('data', data => {
      log += data;
      const found = log.match(/ws:\/\/127\.0\.0\.1:(\d+)\//);
      if (found) { clearTimeout(timer); resolve(`http://127.0.0.1:${found[1]}`); }
    });
  });
  const target = (await (await fetch(`${address}/json/list`)).json()).find(item => item.type === 'page');
  const socket = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise(resolve => socket.addEventListener('open', resolve, { once: true }));
  const waiting = new Map();
  let next = 0;
  socket.addEventListener('message', event => {
    const message = JSON.parse(event.data);
    waiting.get(message.id)?.(message);
    waiting.delete(message.id);
  });
  const send = (method, params = {}) => new Promise((resolve, reject) => {
    waiting.set(++next, message => (message.error ? reject(new Error(`${method}: ${message.error.message}`)) : resolve(message.result)));
    socket.send(JSON.stringify({ id: next, method, params }));
  });

  // Runs fn inside the page. Its arguments and result travel as JSON.
  async function run(fn, ...args) {
    const { result, exceptionDetails } = await send('Runtime.evaluate', {
      expression: `(${fn})(...${JSON.stringify(args)})`, awaitPromise: true, returnByValue: true });
    if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? exceptionDetails.text);
    return result.value;
  }
  async function until(fn, ...args) {
    for (let i = 0; i < 300; i++) {
      if (await run(fn, ...args).catch(() => false)) return;
      await sleep(100);
    }
    throw new Error(`Waited 30 seconds for: ${fn}`);
  }
  const resize = (w, h) => send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: w < 600 });
  // clip: {x, y, width, height} in page pixels; without it, the visible screen.
  async function screenshot(clip) {
    const { data } = await send('Page.captureScreenshot', clip ? { clip: { ...clip, scale: 1 }, captureBeyondViewport: true } : {});
    return Buffer.from(data, 'base64');
  }
  async function close() {
    const ended = new Promise(resolve => child.once('exit', resolve));
    await Promise.race([send('Browser.close').catch(() => {}), sleep(2000)]);
    await Promise.race([ended, sleep(5000)]);
    if (child.exitCode === null) child.kill();
    try { rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch { /* temp folder */ }
  }
  await resize(width, height);
  await send('Page.enable');
  return { goto: url => send('Page.navigate', { url }), run, until, resize, screenshot, close };
}
