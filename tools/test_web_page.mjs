// End-to-end test of docs/index.html in headless Chrome (file://, or PAGE_URL).
// Usage: node tools/test_web_page.mjs SCREENSHOT_DIR FILE...
// Picks FILE... through the page's file input, builds, verifies the three
// download links' SHA-256 against the reference build, and saves screenshots.
import { spawn } from 'node:child_process';
import { mkdtempSync, writeFileSync, rmSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const CHROME = process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const page = fileURLToPath(new URL('../docs/index.html', import.meta.url));
const pageUrl = process.env.PAGE_URL || pathToFileURL(page).href;   // or test a deployed copy
const [shots, ...files] = process.argv.slice(2);
const profile = mkdtempSync(join(tmpdir(), 'pikmin-chrome-'));
const port = 9300 + Math.floor(Math.random() * 500);
const chrome = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`,
  '--no-first-run', '--window-size=900,1400', 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));

let target;
for (let i = 0; i < 50 && !target; i++) {
  await sleep(200);
  try { target = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'); } catch {}
}
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise(r => ws.addEventListener('open', r));
let id = 0;
const pending = new Map();
const problems = [];
ws.addEventListener('message', ({ data }) => {
  const msg = JSON.parse(data);
  if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); }
  if (msg.method === 'Runtime.exceptionThrown') problems.push(msg.params.exceptionDetails.exception?.description ?? msg.params.exceptionDetails.text);
  if (msg.method === 'Runtime.consoleAPICalled' && msg.params.type === 'error') problems.push(msg.params.args.map(a => a.value ?? a.description).join(' '));
});
const send = (method, params = {}) => new Promise((resolve, reject) => {
  const n = ++id;
  pending.set(n, msg => msg.error ? reject(new Error(`${method}: ${msg.error.message}`)) : resolve(msg.result));
  ws.send(JSON.stringify({ id: n, method, params }));
});
const evaluate = async expression => (await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })).result.value;
const shot = async name => writeFileSync(join(shots, name),
  Buffer.from((await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true })).data, 'base64'));

let ok = true;
try {
  await send('Runtime.enable');
  await send('Page.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 900, height: 1400, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url: pageUrl });
  await sleep(1500);
  await shot('1-empty.png');
  const { root } = await send('DOM.getDocument');
  const { nodeId } = await send('DOM.querySelector', { nodeId: root.nodeId, selector: '#pick-files' });
  await send('DOM.setFileInputFiles', { nodeId, files });
  const tPick = Date.now();
  for (let i = 0; i < 600 && await evaluate("document.getElementById('build').disabled"); i++) await sleep(100);
  console.log(`files recognised in ${((Date.now() - tPick) / 1000).toFixed(1)} s`);
  console.log('missing text:', await evaluate("document.getElementById('missing').textContent"));
  console.log('notes:', JSON.stringify(await evaluate("[...document.querySelectorAll('#notes div')].map(d => d.textContent)")));
  await shot('2-ready.png');
  const t0 = Date.now();
  await evaluate("document.getElementById('build').click()");
  let midShot = false;
  for (let i = 0; i < 600; i++) {
    await sleep(200);
    if (!midShot && Date.now() - t0 > 4000) { await shot('3-building.png'); midShot = true; }
    if (await evaluate("document.querySelectorAll('.rom').length === 3 || !document.getElementById('error').hidden")) break;
  }
  console.log(`build took ${((Date.now() - t0) / 1000).toFixed(1)} s in Chrome`);
  const error = await evaluate("document.getElementById('error').hidden ? '' : document.getElementById('error').textContent");
  if (error) throw new Error(error);
  const results = await evaluate(`Promise.all([...document.querySelectorAll('.rom')].map(async card => {
    const a = card.querySelector('a');
    const data = await (await fetch(a.href)).arrayBuffer();
    const digest = [...new Uint8Array(await crypto.subtle.digest('SHA-256', data))].map(b => b.toString(16).padStart(2, '0')).join('');
    return { file: a.getAttribute('download'), size: data.byteLength, digest, chip: card.querySelector('.chip').textContent };
  }))`);
  const config = JSON.parse(readFileSync(fileURLToPath(new URL('../web/config.json', import.meta.url)), 'utf8')).games;
  for (const r of results) {
    const expected = Object.values(config).find(g => g.filename === r.file)?.expectedSha256;
    const match = r.digest === expected;
    ok &&= match && r.size === 0x1000000;
    console.log(`${r.file}: download ${r.size} bytes, ${match ? 'SHA-256 matches reference' : 'MISMATCH'}; chip "${r.chip}"`);
  }
  await shot('4-done-light.png');
  await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: 'dark' }] });
  await sleep(300);
  await shot('5-done-dark.png');
  await send('Emulation.setDeviceMetricsOverride', { width: 400, height: 1400, deviceScaleFactor: 1, mobile: true });
  await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: 'light' }] });
  await sleep(300);
  await shot('6-phone.png');
  console.log('page scrolls sideways at 400px:', await evaluate('document.documentElement.scrollWidth > innerWidth'));
} catch (e) {
  ok = false;
  console.error('FAILED:', e.message);
}
if (problems.length) { ok = false; console.error('page errors:', problems); }
ws.close();
chrome.kill();
await sleep(300);
rmSync(profile, { recursive: true, force: true });
process.exit(ok ? 0 : 1);
