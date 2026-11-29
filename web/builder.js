// Browser/Node port of make_boot_states.py + capture_packs.py + build_native_roms.py.
// Runs the same harness (tools/harness.c compiled to WebAssembly) with the same
// command scripts, so the ROMs are byte-identical to the Python builder's.

export const GAMES = ['PikminPlucking', 'PikminParts', 'PikminPath'];
const STATE_SIZE = 0x61000;
const Z80 = 0x2100c;            // offset of the Z80 address space inside a state
const EWRAM = 0x21000;          // offset of EWRAM inside a state
const DOWNLOAD_BUFFER = 0x27a1c;

export async function sha256Hex(bytes) {
  const digest = await crypto.subtle.digest('SHA-256', bytes);
  return [...new Uint8Array(digest)].map(b => b.toString(16).padStart(2, '0')).join('');
}

// Sort dropped files into the e-Reader ROM, the three .dwn programs and 60 cards.
// files: [{name, data: Uint8Array}]
export async function identifyInputs(files, config) {
  const result = { ereader: null, dwn: {}, cards: {}, warnings: [], ignored: [] };
  for (const game of GAMES) result.cards[game] = new Array(20).fill(null);
  const byLetter = Object.fromEntries(GAMES.map(g => [config.games[g].cardLetter, g]));
  // Pass 1: files recognised by SHA-256. These always win.
  const unknown = [];
  for (const file of files) {
    const hash = await sha256Hex(file.data);
    const dwnGame = GAMES.find(g => config.games[g].dwnSha256 === hash);
    if (hash === config.ereaderSha256) result.ereader = file.data;
    else if (dwnGame) result.dwn[dwnGame] = file.data;
    else if (config.cards[hash]) {
      const [game, number] = config.cards[hash];
      result.cards[game][number - 1] = file.data;
    } else unknown.push(file);
  }
  // Pass 2: unknown dumps only fill slots that are still empty.
  for (const file of unknown) {
    const m = /12-([ABC])0*(\d{1,2})\b/i.exec(file.name);
    if (m && file.name.toLowerCase().endsWith('.raw') && +m[2] >= 1 && +m[2] <= 20) {
      const slot = result.cards[byLetter[m[1].toUpperCase()]];
      if (!slot[+m[2] - 1]) {
        slot[+m[2] - 1] = file.data;
        result.warnings.push(`${file.name}: unknown card dump. The page uses its name for its position (12-${m[1].toUpperCase()}${m[2].padStart(3, '0')}).`);
        continue;
      }
    } else if (!result.ereader && file.data.length === 0x800000 &&
               String.fromCharCode(...file.data.subarray(0xac, 0xb0)) === 'PSAJ') {
      result.ereader = file.data;
      result.warnings.push(`${file.name}: this is not the known Card e-Reader+ (Japan) dump. The page examines it during the procedure.`);
      continue;
    }
    result.ignored.push(file.name);
  }
  return result;
}

export function missingInputs(inputs) {
  const missing = [];
  if (!inputs.ereader) missing.push('Card e-Reader+ (J) ROM');
  for (const [game, n] of [['PikminPlucking', 1], ['PikminParts', 2], ['PikminPath', 3]])
    if (!inputs.dwn[game]) missing.push(`pp${n}.dwn`);
  for (const game of GAMES) {
    const absent = inputs.cards[game].map((c, i) => c ? null : i + 1).filter(Boolean);
    if (absent.length) missing.push(`${game} card(s) ${absent.join(', ')}`);
  }
  return missing;
}

const u32 = (b, o) => new DataView(b.buffer, b.byteOffset).getUint32(o, true);
const u16 = (b, o) => new DataView(b.buffer, b.byteOffset).getUint16(o, true);
const put32 = (b, o, v) => new DataView(b.buffer, b.byteOffset).setUint32(o, v >>> 0, true);
const put16 = (b, o, v) => new DataView(b.buffer, b.byteOffset).setUint16(o, v, true);
const ascii = s => new TextEncoder().encode(s);
const equal = (a, b) => a.length === b.length && a.every((x, i) => x === b[i]);
const hex = h => Uint8Array.from(h.match(/../g) || [], b => parseInt(b, 16));
const CRC_TABLE = Array.from({ length: 256 }, (_, n) => {
  let c = n;
  for (let k = 0; k < 8; k++) c = c & 1 ? (c >>> 1) ^ 0xedb88320 : c >>> 1;
  return c >>> 0;
});
const crc32 = bytes => {
  let c = 0xffffffff;
  for (const b of bytes) c = CRC_TABLE[(c ^ b) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
};

class Harness {
  constructor(module, log) { this.m = module; this.log = log; }
  static async create(createHarness, log = () => {}) {
    const out = [];
    const module = await createHarness({ print: l => out.push(l), printErr: l => log(l) });
    const h = new Harness(module, log);
    h.out = out;
    return h;
  }
  write(path, data) { this.m.FS.writeFile(path, data); }
  read(path) { return this.m.FS.readFile(path); }
  // Equivalent to one `harness ROM < script` process in the Python tools.
  run(script, rom = '/ereader.gba') {
    this.out.length = 0;
    let r = this.m.ccall('harness_open', 'number', ['string'], [rom]);
    if (r) throw new Error(`the emulator cannot load ${rom} (code ${r}).`);
    for (const line of script.trim().split('\n')) {
      r = this.m.ccall('harness_command', 'number', ['string'], [line]);
      if (r < 0) break;
      if (r > 0) throw new Error(`an emulator command failed (${r}): ${line}`);
    }
    return this.out.slice();
  }
}

function makeBootState(h, game, dwn, cfg) {
  h.write(`/${game}.dwn`, dwn);
  // Keys: 8=Start, 80=Down (つうしん), 1=A (menu, GameCube submenu, "save complete").
  const out = h.run(`run 400
run 5 8
run 120
run 5 80
run 30
run 5 1
run 120
run 5 1
run 120
joysend /${game}.dwn
run 600
run 5 1
run 600
until 08053bb6 2000000
save /${game}.ss0`);
  if (!out.includes('joysend ok')) throw new Error(`${game}: the emulated e-Reader did not accept the program.`);
  const s = h.read(`/${game}.ss0`);
  if (u32(s, 0x5c) !== 0x08053bb6 || u16(s, 0x1ce14) !== cfg.menuZ80Pc ||
      !equal(s.subarray(EWRAM + DOWNLOAD_BUFFER, EWRAM + DOWNLOAD_BUFFER + dwn.length - 0x34), dwn.subarray(0x34)))
    throw new Error(`${game}: the recorded state does not show the correct level menu.`);
}

function capturePack(h, game, card) {
  h.write('/card.raw', card);
  h.run(`load /${game}.ss0
run 10
run 4 1
run 60
scan /card.raw
run 240
until 08053bb6 2000000
save /capture.ss0`);
  const s = h.read('/capture.ss0');
  if (u32(s, 0x5c) !== 0x08053bb6 || (u32(s, 0x60) & 0x3f) !== 0x3f)
    throw new Error(`${game}: the card capture did not stop at the correct position.`);
  return s.slice(0, STATE_SIZE);
}

function replaceAll(rom, needle) {
  for (let i = 0; i <= rom.length - needle.length; i++) {
    if (rom[i] === needle[0] && equal(rom.subarray(i, i + needle.length), needle)) {
      rom.fill(0, i, i + needle.length);
      i += needle.length - 1;
    }
  }
}

function buildRom(game, cfg, ereader, loader, captures, config) {
  const n = cfg.native;
  const code = loader.slice();
  put32(code, 0x1000, cfg.progress[0]); put32(code, 0x1004, cfg.progress[1]); put32(code, 0x1008, cfg.progress[2]);
  code.set(ascii(cfg.progress[3]), 0x100c);
  [n.row, n.globalId, n.pc[0], n.pc[1]].forEach((v, i) => put32(code, 0x1100 + 4 * i, v));
  [cfg.cardData[0], cfg.cardData[1], game === 'PikminPath' ? 0x0200c712 : 0].forEach((v, i) => put32(code, 0x1110 + 4 * i, v));

  if (ereader.length !== 0x800000 || String.fromCharCode(...ereader.subarray(0xac, 0xb0)) !== 'PSAJ' ||
      !equal(ereader.subarray(0x53bb4, 0x53bbc), Uint8Array.of(0x00, 0x22, 0x05, 0xdf, 0x70, 0x47, 0x00, 0x00)))
    throw new Error('this e-Reader firmware version is not supported.');
  const rom = new Uint8Array(0x1000000);
  rom.set(ereader);
  put32(rom, 0, 0xea000000 | ((0x800000 - 8) / 4));
  put16(rom, 0x53bb4, 0x4b00); put16(rom, 0x53bb6, 0x4718); put32(rom, 0x53bb8, 0x08800c01);
  rom.set(ascii(cfg.title.slice(0, 12).padEnd(12, ' ')), 0xa0);
  rom.set(ascii(cfg.gamecode), 0xac);
  let sum = 0;
  for (let i = 0xa0; i < 0xbd; i++) sum += rom[i];
  rom[0xbd] = (-sum - 0x19) & 255;
  replaceAll(rom.subarray(0, 0x800000), ascii('FLASH1M_V103'));
  for (const [offset, data] of config.romPatches) rom.set(hex(data), offset);   // English font glyphs
  rom.set(code, 0x800000);
  rom.set(hex(cfg.gfxTable), config.gfxTableOffset);                               // English graphics

  captures.forEach((capture, i) => {
    const state = capture.slice();
    state.fill(0, 0x390, 0x3a0);  // host audio history, never restored by the cartridge
    const page = i < 10 ? 0 : 1;
    const off = Z80 + cfg.flashWrite;
    if (state[off] !== 0xcf || state[off + 1] !== 0x1c) throw new Error(`${game} card ${i + 1}: the program is not correct.`);
    state[off] = 0; state[off + 1] = 0;  // SRAM hook replaces the e-Reader flash service
    for (const [address, length, crc, replacement] of cfg.textPatches) {   // English text
      const at = Z80 + address;
      if (crc32(state.subarray(at, at + length)) !== crc) throw new Error(`${game}: the text at ${address.toString(16)} is not correct.`);
      state.set(hex(replacement), at);
    }
    for (const [address, value] of cfg.undim) {   // all 60 levels shown bright
      const at = Z80 + address;
      if (state[at] !== 0x21 || state[at + 1] !== value || state[at + 2] !== 0) throw new Error(`${game}: the menu code is not correct.`);
      state[at + 1] = 0xc0;
    }
    const stub = new Uint8Array(6);
    stub[0] = 0xcd; put16(stub, 1, n.redraw[page]); stub[3] = 0xc3; put16(stub, 4, n.loop[page]);
    state.set(stub, Z80 + 0xf400);
    state.set(hex(config.menuSoundStubs), Z80 + 0xf406);   // left/right: Up/Down menu sounds
    put16(state, 0x1ce14, 0xf400);
    const bScan = Uint8Array.of(0x2a, 0xc2, 0x00, 0x7d, 0xe6, 0x02);  // B opened the card scanner
    const at = a => Z80 + a;
    if (game !== 'PikminPath') {
      for (const a of n.pc) {
        if (!equal(state.subarray(at(a), at(a) + 6), bScan)) throw new Error(`${game}: the menu code is not correct.`);
        state[at(a) + 5] = 0;
      }
    } else {
      for (let a = 0xcdba; a < 0xd428; a++)
        if (equal(state.subarray(at(a), at(a) + 6), bScan)) state[at(a) + 5] = 0;
    }
    rom.set(state, 0x810000 + i * STATE_SIZE);
  });
  return rom;
}

// Boot a finished ROM and return its screen after `frames` frames as RGBA (240x160).
function previewRom(h, data, frames = 200) {
  h.write('/out.gba', data);
  h.run(`run ${frames}\nshot /shot.ppm`, '/out.gba');
  const ppm = h.read('/shot.ppm');
  const rgb = ppm.subarray(ppm.length - 240 * 160 * 3);
  const rgba = new Uint8ClampedArray(240 * 160 * 4);
  for (let i = 0; i < 240 * 160; i++) {
    rgba[4 * i] = rgb[3 * i]; rgba[4 * i + 1] = rgb[3 * i + 1]; rgba[4 * i + 2] = rgb[3 * i + 2]; rgba[4 * i + 3] = 255;
  }
  h.m.FS.unlink('/out.gba');
  return rgba;
}

const tick = () => new Promise(resolve => setTimeout(resolve, 0));

// inputs: result of identifyInputs (complete).
// Returns [{game, filename, data, sha256, expected, preview?}].
export async function buildAll({ createHarness, inputs, loader, config, onProgress = () => {}, log = () => {}, previews = false }) {
  const h = await Harness.create(createHarness, log);
  h.write('/ereader.gba', inputs.ereader);
  const total = 3 * 22;
  let done = 0;
  const step = async text => { onProgress(++done / total, text); await tick(); };
  const roms = [];
  for (const game of GAMES) {
    const cfg = config.games[game];
    makeBootState(h, game, inputs.dwn[game], cfg);
    await step(`${cfg.title}: received the GameCube upload`);
    const captures = [];
    for (let i = 0; i < 20; i++) {
      captures.push(capturePack(h, game, inputs.cards[game][i]));
      await step(`${cfg.title}: scanned card ${i + 1}/20`);
    }
    const data = buildRom(game, cfg, inputs.ereader, loader, captures, config);
    const sha256 = await sha256Hex(data);
    const preview = previews ? previewRom(h, data) : null;
    roms.push({ game, filename: cfg.filename, data, sha256, expected: cfg.expectedSha256, preview });
    await step(`${cfg.title}: ROM assembled`);
  }
  return roms;
}
