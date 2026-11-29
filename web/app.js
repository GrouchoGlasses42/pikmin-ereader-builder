// Page logic. Inlined after builder.js by tools/build_web.py, with the
// harness (createHarness), config and loader embedded in the same file.
const CONFIG = __CONFIG_JSON__;
const LOADER = Uint8Array.from(atob('__LOADER_B64__'), c => c.charCodeAt(0));

const STRINGS = {
    title: 'Three standalone GBA ROMs with all 60 levels',
    lede: 'This page makes GBA ROMs of Plucking Pikmin, Marching Pikmin and Connecting Pikmin. It uses the Japanese Card e-Reader+ ROM, three files from the Pikmin 2 disc and the 60 level cards. Each ROM is in English and has all 60 levels. Each ROM starts on the original level screen and saves the levels that you complete.',
    trust1: 'The page operates only in your browser. It does not send your files to a server.',
    trust2: 'The page does not contain game files. You must supply your files.',
    step1: 'Add your files',
    needsTitle: 'Necessary files',
    need1Title: 'The Card e-Reader+ ROM (Japan)',
    need1: 'This is a dump of the Japanese e-Reader+ cartridge (8 MiB). The No-Intro name is <span class="path">1123 - Card e-Reader+ (Japan).gba</span>.',
    need2Title: 'The files pp1.dwn, pp2.dwn and pp3.dwn from your Pikmin 2 disc',
    need2: 'These files are the three minigames that the GameCube sends to the e-Reader. Use Dolphin to extract them from your Pikmin 2 (Japan) disc image (.iso or .rvz):',
    dolphin1: 'In Dolphin, right-click <b>Pikmin 2</b> (Japan, GPVJ01). Click <b>Properties</b>.',
    dolphin2: 'Click the <b>Filesystem</b> tab. Expand <span class="path">user › Ebisawa › card_e_reader</span>.',
    dolphin3: 'Right-click <span class="path">pp1.dwn</span>. Click <b>Extract File…</b>. Select a folder for the file.',
    dolphin4: 'Do step 3 again for <span class="path">pp2.dwn</span> and <span class="path">pp3.dwn</span>.',
    need3Title: 'The 60 Pikmin level cards',
    need3: 'The easiest procedure is to use the No-Intro <b>Nintendo - Game Boy Advance (e-Cards)</b> archive. Add the full .zip file. Do not extract it. The page uses only the 60 Pikmin cards (12-A001 to 12-C020), also from a 700 MB archive. You can also add .raw files, folders or smaller .zip files.',
    dropText: 'Drag the files to this area, or select the files or a folder. The order is not important. The page identifies each file by its contents. Thus the file names are not important, and the page does not use other files.',
    chooseFiles: 'Select files', chooseFolder: 'Select a folder',
    ereader: 'Card e-Reader+ (Japan) ROM', ereaderSub: '1123 - Card e-Reader+ (Japan).gba, 8 MiB',
    program: 'program', cards: 'cards',
    found: 'Found', missingPill: 'Not found',
    step2: 'Make the ROMs',
    buildButton: 'Make the ROMs',
    stillMissing: 'Files not found: ',
    ready: 'All necessary files are found. The procedure takes approximately 15 seconds.',
    building: 'Wait. The page makes the ROMs.',
    upload: 'GameCube program received', scanned: 'card scanned', assembled: 'ROM complete',
    done: 'The three ROMs are complete.',
    failed: 'The procedure stopped: ',
    step3: 'Download',
    romsEmpty: 'The completed ROMs show here. Each ROM shows an image of its first screen as a check.',
    romsHelp: 'Use a GBA emulator. The ROM saves your results in a usual 32 KiB .sav file. Left or right: select a different column (hold the button to move fast). Up or down: select a level. A: start the level. L + R + Select: go back to the level screen.',
    download: 'Download',
    matches: 'Same as the reference ROM',
    differs: 'Not the same as the reference ROM. A possible cause is a different card dump. The ROM can operate correctly.',
    scanning: 'File:',
    skippedInArchives: 'other files in the archives are not necessary. The page did not use them.',
    unreadableEntry: 'has a compression or an encryption that the page cannot read. Extract the archive. Then add the files.',
    bigInnerZip: 'is a large compressed .zip file in a different .zip file. Extract the outer .zip file. Then add this file.',
    tooDeep: 'is in too many levels of .zip files (more than four). Extract it. Then add it again.',
    badZip: 'is not a correct .zip archive: ',
    discImage: 'is a disc image. The page does not use disc images. Use Dolphin to extract pp1.dwn, pp2.dwn and pp3.dwn (refer to the procedure above).',
    unknownProgram: 'is an e-Reader program. It is not one of the three Pikmin 2 (Japan) programs.',
    ignored: 'Not used: ',
    footer1: 'The page emulates the GameCube link cable. The e-Reader firmware receives each program and reads each card, as on a real GBA. The emulator is mGBA (MPL-2.0, github.com/mgba-emu/mgba).',
    footer2: 'With the same files, the page always makes the same ROMs, byte for byte.',
    footer3: 'Source code and technical data: <a href="https://github.com/GrouchoGlasses42/pikmin-ereader-builder">github.com/GrouchoGlasses42/pikmin-ereader-builder</a>.',
};

const GAME_INFO = {
  PikminPlucking: { name: 'Plucking Pikmin', jp: 'ひっこぬきピクミン', dwn: 'pp1.dwn', color: 'var(--plucking)' },
  PikminParts: { name: 'Marching Pikmin', jp: 'てくてくピクミン', dwn: 'pp2.dwn', color: 'var(--marching)' },
  PikminPath: { name: 'Connecting Pikmin', jp: 'つなげてピクミン', dwn: 'pp3.dwn', color: 'var(--connecting)' },
};

const t = key => STRINGS[key];
const $ = id => document.getElementById(id);

const pool = new Map();   // name|size -> {name, data}
let inputs = { ereader: null, dwn: {}, cards: Object.fromEntries(GAMES.map(g => [g, new Array(20).fill(null)])), warnings: [], ignored: [] };
let notes = [];
let roms = [];
let building = false;
let lastStatus = null;

function applyText() {
  document.querySelectorAll('[data-i18n]').forEach(el => { el.innerHTML = t(el.dataset.i18n); });
  render();
}

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === 'style') node.style.cssText = v; else if (k === 'text') node.textContent = v; else node.setAttribute(k, v);
  }
  node.append(...children.filter(c => c != null));
  return node;
}

function render() {
  const list = $('checklist');
  list.replaceChildren();
  const pill = ok => el('span', { class: ok ? 'pill ok' : 'pill', text: ok ? t('found') : t('missingPill') });
  list.append(el('div', { class: 'item' },
    el('span', { class: 'name', text: t('ereader') }), pill(inputs.ereader),
    el('span', { class: 'sub', text: t('ereaderSub') })));
  for (const game of Object.keys(GAME_INFO)) {
    const info = GAME_INFO[game];
    const cards = inputs.cards[game];
    const count = cards.filter(Boolean).length;
    const letter = CONFIG.games[game].cardLetter;
    list.append(el('div', { class: 'item game', style: `--game:${info.color}` },
      el('span', { class: 'name' }, info.name, el('span', { class: 'jp', text: info.jp })),
      el('span', { class: count === 20 && inputs.dwn[game] ? 'pill ok' : 'pill', text: `${count}/20 ${t('cards')}` }),
      el('span', { class: 'sub' }, `${info.dwn} (${t('program')}): `, el('b', { text: inputs.dwn[game] ? t('found') : t('missingPill') })),
      el('div', { class: 'cards', 'aria-label': `${count}/20` }, ...cards.map((c, i) =>
        el('i', { class: c ? 'on' : '', title: `12-${letter}${String(i + 1).padStart(3, '0')}` }))),
      el('div', { class: 'cardlabels', 'aria-hidden': 'true' }, el('span', { text: `12-${letter}001` }), el('span', { text: `12-${letter}020` }))));
  }
  $('notes').replaceChildren(...notes.map(n => el('div', { text: n })));

  const missing = [];
  if (!inputs.ereader) missing.push(t('ereader'));
  for (const game of GAMES) {
    if (!inputs.dwn[game]) missing.push(GAME_INFO[game].dwn);
    const absent = inputs.cards[game].filter(c => !c).length;
    if (absent) missing.push(`${GAME_INFO[game].name}: ${absent} ${t('cards')}`);
  }
  $('build').disabled = building || missing.length > 0;
  $('missing').textContent = building || roms.length ? '' : missing.length ? t('stillMissing') + missing.join(', ') : t('ready');
  $('step-build').classList.toggle('done', roms.length > 0);
  $('build').classList.toggle('primary', roms.length === 0);
  $('step-files').classList.toggle('done', missing.length === 0);
  if (lastStatus) $('status').textContent = lastStatus();
  renderRoms();
}

function renderRoms() {
  $('roms-empty').hidden = roms.length > 0;
  $('roms-help').hidden = roms.length === 0;
  $('step-roms').classList.toggle('done', roms.length > 0);
  const box = $('roms');
  box.replaceChildren(...roms.map(rom => {
    const info = GAME_INFO[rom.game];
    const canvas = el('canvas', { width: '240', height: '160', 'aria-label': `${info.name}: first screen of the ROM` });
    if (rom.preview) canvas.getContext('2d').putImageData(new ImageData(rom.preview, 240, 160), 0, 0);
    const match = rom.sha256 === rom.expected;
    return el('div', { class: 'rom', style: `--game:${info.color}` }, canvas,
      el('div', { class: 'meta' },
        el('span', { class: 'fname', text: rom.filename }),
        el('span', { class: match ? 'chip good' : 'chip warn', text: match ? t('matches') : t('differs') }),
        el('span', { class: 'hash', text: `SHA-256 ${rom.sha256}` }),
        el('a', { class: 'button primary', href: rom.url, download: rom.filename, text: `${t('download')} (16 MiB)` })));
  }));
}

// .zip support. Archives are read lazily: only the zip directory, then the
// entries that can matter. Every needed file's size and CRC-32 is in the
// config, so a large collection (hundreds of MB, one zip per card) costs a few
// small reads instead of loading or unpacking the whole archive.
const WANTED = new Set(CONFIG.wanted);
const blobSource = blob => ({ size: blob.size, read: async (offset, length) => new Uint8Array(await blob.slice(offset, offset + length).arrayBuffer()) });
const bytesSource = bytes => ({ size: bytes.length, read: async (offset, length) => bytes.subarray(offset, offset + length) });
const inflate = async raw => new Uint8Array(await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer());
const isZipMagic = b => b.length >= 4 && b[0] === 0x50 && b[1] === 0x4b && b[2] === 0x03 && b[3] === 0x04;

async function zipDirectory(src) {
  const tailLength = Math.min(src.size, 22 + 0xffff);
  const tail = await src.read(src.size - tailLength, tailLength);
  const tv = new DataView(tail.buffer, tail.byteOffset, tail.byteLength);
  let e = -1;
  for (let i = tail.length - 22; i >= 0; i--) if (tv.getUint32(i, true) === 0x06054b50) { e = i; break; }
  if (e < 0) throw new Error('no zip directory found');
  let count = tv.getUint16(e + 10, true), cdSize = tv.getUint32(e + 12, true), cdOffset = tv.getUint32(e + 16, true);
  if (count === 0xffff || cdSize === 0xffffffff || cdOffset === 0xffffffff) {   // ZIP64
    if (e < 20 || tv.getUint32(e - 20, true) !== 0x07064b50) throw new Error('damaged ZIP64 directory');
    const rec = await src.read(Number(tv.getBigUint64(e - 20 + 8, true)), 56);
    const rv = new DataView(rec.buffer, rec.byteOffset, rec.byteLength);
    if (rv.getUint32(0, true) !== 0x06064b50) throw new Error('damaged ZIP64 directory');
    count = Number(rv.getBigUint64(32, true)); cdSize = Number(rv.getBigUint64(40, true)); cdOffset = Number(rv.getBigUint64(48, true));
  }
  const cd = await src.read(cdOffset, cdSize);
  const v = new DataView(cd.buffer, cd.byteOffset, cd.byteLength);
  const entries = [];
  let p = 0;
  for (let n = 0; n < count; n++) {
    if (p + 46 > cd.length || v.getUint32(p, true) !== 0x02014b50) throw new Error('damaged zip directory');
    const flags = v.getUint16(p + 8, true), method = v.getUint16(p + 10, true), crc = v.getUint32(p + 16, true);
    let csize = v.getUint32(p + 20, true), size = v.getUint32(p + 24, true), local = v.getUint32(p + 42, true);
    const nameLength = v.getUint16(p + 28, true), extraLength = v.getUint16(p + 30, true), commentLength = v.getUint16(p + 32, true);
    const path = new TextDecoder().decode(cd.subarray(p + 46, p + 46 + nameLength));
    for (let q = p + 46 + nameLength, end = q + extraLength; q + 4 <= end; q += 4 + v.getUint16(q + 2, true)) {
      if (v.getUint16(q, true) !== 1) continue;                               // ZIP64 sizes/offset
      let r = q + 4;
      if (size === 0xffffffff) { size = Number(v.getBigUint64(r, true)); r += 8; }
      if (csize === 0xffffffff) { csize = Number(v.getBigUint64(r, true)); r += 8; }
      if (local === 0xffffffff) local = Number(v.getBigUint64(r, true));
    }
    p += 46 + nameLength + extraLength + commentLength;
    entries.push({ path, name: path.split('/').pop(), flags, method, crc, csize, size, local });
  }
  return entries;
}

async function zipDataOffset(src, entry) {
  const head = await src.read(entry.local, 30);
  const hv = new DataView(head.buffer, head.byteOffset, head.byteLength);
  if (head.length < 30 || hv.getUint32(0, true) !== 0x04034b50) throw new Error(`${entry.name}: damaged entry`);
  return entry.local + 30 + hv.getUint16(26, true) + hv.getUint16(28, true);
}

// A stored (uncompressed) entry is a plain byte range of its parent: read it in place.
async function zipSubSource(src, entry) {
  const start = await zipDataOffset(src, entry);
  return { size: entry.csize, read: (offset, length) => src.read(start + offset, Math.max(0, Math.min(length, entry.csize - offset))) };
}

async function zipExtract(src, entry) {
  const raw = await src.read(await zipDataOffset(src, entry), entry.csize);
  const data = entry.method === 0 ? raw.slice() : await inflate(raw);
  if (data.length !== entry.size) throw new Error(`${entry.name}: did not unpack correctly`);
  return data;
}

let scan = { skipped: 0, unreadable: 0, entries: 0, unopened: [] };

async function scanZip(src, label, depth = 0) {
  let entries;
  try { entries = await zipDirectory(src); } catch (error) { notes.push(`${label} ${t('badZip')}${error.message}`); return; }
  for (const entry of entries) {
    const name = entry.name, lower = name.toLowerCase();
    if (!name || entry.path.startsWith('__MACOSX/') || name.startsWith('.')) continue;
    if (++scan.entries % 200 === 0) { $('scanning').textContent = `${t('scanning')} ${label} (${scan.entries})`; await new Promise(r => setTimeout(r)); }
    const known = WANTED.has(`${entry.size}:${entry.crc}`);
    const isZip = lower.endsWith('.zip');
    const byName = (/12-[abc]\d{3}/.test(lower) && lower.endsWith('.raw') && entry.size <= 65536) ||
      (lower.endsWith('.dwn') && entry.size <= 65536) || (entry.size === 0x800000 && lower.includes('e-reader'));
    if (!known && !isZip && !byName) { scan.skipped++; continue; }
    if ((entry.flags & 1) || (entry.method !== 0 && entry.method !== 8)) {      // encrypted, or e.g. Deflate64/LZMA
      scan.unreadable++;
      if (known || byName || isZip) scan.unopened.push(`${label}: ${name} ${t('unreadableEntry')}`);
      continue;
    }
    if (isZip) {
      if (depth >= 4) { scan.unopened.push(`${label}: ${name} ${t('tooDeep')}`); continue; }
      try {
        if (entry.method === 0) await scanZip(await zipSubSource(src, entry), name, depth + 1);
        else if (entry.csize <= 64 * 1024 * 1024) await scanZip(bytesSource(await zipExtract(src, entry)), name, depth + 1);
        else scan.unopened.push(`${label}: ${name} ${t('bigInnerZip')}`);
      } catch (error) { notes.push(`${label}: ${error.message}`); }
      continue;
    }
    let data;
    try { data = await zipExtract(src, entry); } catch (error) { notes.push(`${label}: ${error.message}`); continue; }
    pool.set(`${name}|${data.length}`, { name, data });
  }
}

async function addFiles(fileList) {
  notes = [];
  scan = { skipped: 0, unreadable: 0, entries: 0, unopened: [] };
  $('scanning').hidden = false;
  try {
  for (const file of fileList) {
    const lower = file.name.toLowerCase();
    if (file.name.startsWith('.')) continue;
    if (/\.(iso|rvz|gcm|gcz|wia|ciso|nkit)$/.test(lower)) { notes.push(`${file.name} ${t('discImage')}`); continue; }
    $('scanning').textContent = `${t('scanning')} ${file.name}`;
    const source = blobSource(file);
    if (lower.endsWith('.zip') || isZipMagic(await source.read(0, 4))) { await scanZip(source, file.name); continue; }
    if (file.size > 16 * 1024 * 1024) { if (file.size > 256 * 1024 * 1024) notes.push(`${file.name} ${t('discImage')}`); continue; }
    pool.set(`${file.name}|${file.size}`, { name: file.name, data: new Uint8Array(await file.arrayBuffer()) });
  }
  } finally { $('scanning').hidden = true; }
  if (scan.skipped) notes.push(`${scan.skipped} ${t('skippedInArchives')}`);
  inputs = await identifyInputs([...pool.values()], CONFIG);
  if (missingInputs(inputs).length) notes.push(...scan.unopened);
  const unknownDwn = inputs.ignored.filter(n => n.toLowerCase().endsWith('.dwn'));
  unknownDwn.forEach(n => notes.push(`${n} ${t('unknownProgram')}`));
  notes.push(...inputs.warnings);
  const ignored = inputs.ignored.filter(n => !n.toLowerCase().endsWith('.dwn'));
  if (ignored.length) notes.push(t('ignored') + ignored.slice(0, 8).join(', ') + (ignored.length > 8 ? ` (+${ignored.length - 8})` : ''));
  render();
}

async function filesFromDrop(dataTransfer) {
  // webkitGetAsEntry must be called synchronously, before any await.
  const entries = [...dataTransfer.items].map(item => item.webkitGetAsEntry?.()).filter(Boolean);
  if (!entries.length) return [...dataTransfer.files];
  const files = [];
  const walk = async entry => {
    if (entry.isFile) files.push(await new Promise((resolve, reject) => entry.file(resolve, reject)));
    else if (entry.isDirectory) {
      const reader = entry.createReader();
      for (;;) {
        const batch = await new Promise((resolve, reject) => reader.readEntries(resolve, reject));
        if (!batch.length) break;
        for (const child of batch) await walk(child);
      }
    }
  };
  for (const entry of entries) await walk(entry);
  return files;
}

async function build() {
  building = true;
  roms.forEach(r => URL.revokeObjectURL(r.url));
  roms = [];
  $('error').hidden = true;
  $('progress').hidden = false;
  lastStatus = () => t('building');
  render();
  try {
    const result = await buildAll({
      createHarness, inputs, loader: LOADER, config: CONFIG, previews: true,
      onProgress: (fraction, text) => {
        $('bar').style.width = `${(fraction * 100).toFixed(1)}%`;
        const [title, what] = text.split(': ');
        const name = GAME_INFO[Object.keys(GAME_INFO).find(g => CONFIG.games[g].title === title)]?.name ?? title;
        lastStatus = () => {
          const m = /scanned card (\d+)\/20/.exec(what);
          const label = m ? `${t('scanned')} ${m[1]}/20` : what.includes('upload') ? t('upload') : t('assembled');
          return `${name}: ${label}`;
        };
        $('status').textContent = lastStatus();
      },
    });
    roms = result.map(rom => ({ ...rom, url: URL.createObjectURL(new Blob([rom.data], { type: 'application/octet-stream' })) }));
    lastStatus = () => t('done');
  } catch (error) {
    console.error(error);
    $('error').textContent = t('failed') + (error?.message ?? error);
    $('error').hidden = false;
    lastStatus = null;
    $('progress').hidden = true;
  }
  building = false;
  render();
}

$('pick-files').addEventListener('change', e => { addFiles([...e.target.files]); e.target.value = ''; });
$('pick-folder').addEventListener('change', e => { addFiles([...e.target.files]); e.target.value = ''; });
$('build').addEventListener('click', build);
let dragDepth = 0;
addEventListener('dragenter', e => { e.preventDefault(); dragDepth++; document.body.classList.add('dragging'); });
addEventListener('dragleave', () => { if (--dragDepth <= 0) { dragDepth = 0; document.body.classList.remove('dragging'); } });
addEventListener('dragover', e => e.preventDefault());
addEventListener('drop', async e => {
  e.preventDefault();
  dragDepth = 0;
  document.body.classList.remove('dragging');
  addFiles(await filesFromDrop(e.dataTransfer));
});
applyText();
