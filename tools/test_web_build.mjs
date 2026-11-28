// Run the browser builder under Node and compare with the Python build's hashes.
// Usage: node tools/test_web_build.mjs INPUT_DIR... [--out DIR]
// Every file under the given folders is offered, as if dropped on the page.
import { readFileSync, readdirSync, statSync, writeFileSync, mkdirSync } from 'node:fs';
import { join, basename } from 'node:path';
import { fileURLToPath } from 'node:url';

const web = fileURLToPath(new URL('../web/', import.meta.url));
const { identifyInputs, missingInputs, buildAll } = await import(join(web, 'builder.js'));
const createHarness = (await import(join(web, 'harness.mjs'))).default;
const config = JSON.parse(readFileSync(join(web, 'config.json'), 'utf8'));
const loader = new Uint8Array(readFileSync(join(web, 'loader.bin')));

const args = process.argv.slice(2);
const outIndex = args.indexOf('--out');
const outDir = outIndex >= 0 ? args.splice(outIndex, 2)[1] : null;
const files = [];
const walk = p => statSync(p).isDirectory() ? readdirSync(p).forEach(n => walk(join(p, n)))
  : files.push({ name: basename(p), data: new Uint8Array(readFileSync(p)) });
args.forEach(walk);

const inputs = await identifyInputs(files, config);
inputs.warnings.forEach(w => console.log('warning:', w));
const missing = missingInputs(inputs);
if (missing.length) { console.error('missing:', missing.join('; ')); process.exit(1); }
const t0 = Date.now();
const roms = await buildAll({ createHarness, inputs, loader, config,
  onProgress: (f, text) => { if (text.includes('ROM') || text.includes('upload')) console.log(`${(f * 100).toFixed(0)}% ${text}`); } });
let ok = true;
for (const rom of roms) {
  const match = rom.sha256 === rom.expected;
  ok &&= match;
  console.log(`${rom.filename}: ${rom.sha256} ${match ? 'matches the Python build' : 'DIFFERS from ' + rom.expected}`);
  if (outDir) { mkdirSync(outDir, { recursive: true }); writeFileSync(join(outDir, rom.filename), rom.data); }
}
console.log(`built in ${((Date.now() - t0) / 1000).toFixed(1)} s`);
process.exit(ok ? 0 : 1);
