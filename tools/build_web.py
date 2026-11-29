"""Generate the browser builder's assets in ../web (maintainer tool).

Usage:
  python tools/build_web.py /path/to/mgba/build-wasm [/path/to/reference-roms]

Writes:
  web/loader.bin    native_loader.s assembled (our code only, no Nintendo data)
  web/config.json   per-game constants shared with build_native_roms.py, and
                    SHA-256 pins for the inputs and (optionally) expected ROMs
  web/harness.mjs + web/harness.wasm   tools/harness.c + mGBA as WebAssembly (Node test)
  docs/index.html   the page: one self-contained file that works offline
                    (double-click) or from any static host (GitHub Pages: /docs)

Needs Clang + pyelftools (for the loader), an Emscripten mGBA build, and the
original inputs in the project folder to record their hashes. End users of
the web page need none of this.
"""
from pathlib import Path
import base64
import hashlib
import json
import shutil
import subprocess
import zlib
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_roms import assemble, GAMES, PROGRESS, SOURCE  # noqa: E402
from build_native_roms import NATIVE, CARD_DATA, FLASH_WRITE, ROM_FILENAMES, UNDIM, MENU_SOUND_STUBS  # noqa: E402
from extract_disc import DOWNLOADS  # noqa: E402
from make_boot_states import MENU_Z80_PC, EREADER  # noqa: E402
import translation  # noqa: E402

WEB = SOURCE / 'web'
# (size, CRC-32) of pp1-3.dwn, pinned like their SHA-256 in extract_disc.py.
DWN_SIZE_CRC = {'PikminPlucking': (19902, 2985867157), 'PikminParts': (17267, 3055130262),
                'PikminPath': (20277, 2881956304)}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    wasm_build = Path(sys.argv[1]).resolve()
    WEB.mkdir(exist_ok=True)

    (WEB / 'loader.bin').write_bytes(assemble(SOURCE / 'tools/native_loader.s'))

    cards = {}
    ereader = (SOURCE / EREADER).read_bytes()
    # size:crc32 of every needed file, so the page can pick them out of large
    # zip archives from the zip directory alone, without unpacking the rest.
    wanted = {f'{len(ereader)}:{zlib.crc32(ereader)}', *(f'{n}:{c}' for n, c in DWN_SIZE_CRC.values())}
    for game in GAMES:
        for number, card in enumerate(sorted((SOURCE / game).glob('*.raw')), 1):
            cards[sha256(card)] = [game, number]
            data = card.read_bytes()
            wanted.add(f'{len(data)}:{zlib.crc32(data)}')
    expected = {}
    if len(sys.argv) == 3:
        manifest = json.loads((Path(sys.argv[2]) / 'manifest.json').read_text())
        expected = {game: record['sha256'] for game, record in manifest.items()}
    config = {
        'games': {game: {
            'title': title, 'gamecode': gamecode, 'filename': ROM_FILENAMES[game],
            'progress': [*PROGRESS[game][:3], PROGRESS[game][3].decode()],
            'native': {'row': NATIVE[game][0], 'globalId': NATIVE[game][1], 'redraw': NATIVE[game][2],
                       'loop': NATIVE[game][3], 'pc': NATIVE[game][4]},
            'cardData': CARD_DATA[game], 'flashWrite': FLASH_WRITE[game], 'undim': UNDIM[game],
            # original text as length + CRC-32 only: the page carries no game text
            'textPatches': [[a, len(o), zlib.crc32(o), n.hex()] for a, o, n in translation.state_patches(game)],
            'gfxTable': translation.gfx_table(game).hex(),
            'menuZ80Pc': MENU_Z80_PC[game],
            'dwnSha256': DOWNLOADS[game][1], 'dwnPath': DOWNLOADS[game][0],
            'cardLetter': 'ABC'[list(GAMES).index(game)],
            'expectedSha256': expected.get(game),
        } for game, (title, gamecode) in GAMES.items()},
        'ereaderSha256': sha256(SOURCE / EREADER),
        'cards': cards,
        'menuSoundStubs': MENU_SOUND_STUBS.hex(),
        'gfxTableOffset': 0x800000 + translation.GFX_TABLE,
        'romPatches': [[offset, data.hex()] for offset, data in translation.rom_patches()],
        'wanted': sorted(wanted),
    }
    (WEB / 'config.json').write_text(json.dumps(config, indent=1) + '\n')

    defines = next(line.split('=', 1)[1].split() for line in (wasm_build / 'build.ninja').read_text().splitlines()
                   if line.startswith('  DEFINES ='))
    emcc = shutil.which('emcc')
    if not emcc:
        sys.exit('emcc not found: source emsdk_env.sh first')
    subprocess.run([emcc, '-O3', '-D_GNU_SOURCE', *defines,
                    '-I' + str(wasm_build.parent / 'include'), '-I' + str(wasm_build / 'include'),
                    str(SOURCE / 'tools/harness.c'), str(wasm_build / 'libmgba.a'),
                    '-o', str(WEB / 'harness.mjs'),
                    '-sMODULARIZE', '-sEXPORT_ES6', '-sEXPORT_NAME=createHarness',
                    '-sENVIRONMENT=web,worker,node', '-sALLOW_MEMORY_GROWTH', '-sSTACK_SIZE=1048576',
                    '-sFORCE_FILESYSTEM', '-sEXPORTED_FUNCTIONS=_harness_open,_harness_command',
                    '-sEXPORTED_RUNTIME_METHODS=FS,ccall'], check=True)
    # Classic-script build with the wasm embedded, for the single-file page.
    single = SOURCE / 'build' / 'harness-single.js'
    single.parent.mkdir(exist_ok=True)
    subprocess.run([emcc, '-O3', '-D_GNU_SOURCE', *defines,
                    '-I' + str(wasm_build.parent / 'include'), '-I' + str(wasm_build / 'include'),
                    str(SOURCE / 'tools/harness.c'), str(wasm_build / 'libmgba.a'),
                    '-o', str(single), '-sMODULARIZE', '-sEXPORT_NAME=createHarness', '-sSINGLE_FILE',
                    '-sENVIRONMENT=web', '-sALLOW_MEMORY_GROWTH', '-sSTACK_SIZE=1048576',
                    '-sFORCE_FILESYSTEM', '-sEXPORTED_FUNCTIONS=_harness_open,_harness_command',
                    '-sEXPORTED_RUNTIME_METHODS=FS,ccall'], check=True)
    parts = {
        '/*HARNESS*/': single.read_text(),
        '/*BUILDER*/': (WEB / 'builder.js').read_text(),
        '/*APP*/': (WEB / 'app.js').read_text()
            .replace('__CONFIG_JSON__', json.dumps(config))
            .replace('__LOADER_B64__', base64.b64encode((WEB / 'loader.bin').read_bytes()).decode()),
    }
    page = (WEB / 'page.html').read_text()
    # Screenshot gallery (web/screenshots, also shown in the README), inlined
    # so the page stays a single self-contained file.
    figures = []
    for game, title, color in (('plucking', 'Plucking', '--plucking'), ('marching', 'Marching', '--marching'),
                               ('connecting', 'Connecting', '--connecting')):
        shots = ''.join(
            f'<img src="data:image/png;base64,{base64.b64encode((WEB / "screenshots" / f"{game}-{kind}.png").read_bytes()).decode()}"'
            f' width="240" height="160" alt="{title} Pikmin: {label}">'
            for kind, label in (('menu', 'the level menu with all 60 levels'), ('level', 'a level with English text')))
        figures.append(f'<figure style="--game:var({color})"><div class="shots">{shots}</div>'
                       f'<figcaption>{title}<span>Pikmin</span></figcaption></figure>')
    page = page.replace('<!--GALLERY-->', '  <section class="gallery" aria-label="Screenshots">' + ''.join(figures) + '</section>', 1)
    for marker, text in parts.items():
        if '</script' in text.lower():
            sys.exit(f'{marker} contains </script')
        page = page.replace(marker, text, 1)
    (SOURCE / 'docs').mkdir(exist_ok=True)
    (SOURCE / 'docs' / 'index.html').write_text(page)
    for path in [WEB / n for n in ('loader.bin', 'config.json', 'harness.mjs', 'harness.wasm')] + [SOURCE / 'docs' / 'index.html']:
        print(path, path.stat().st_size)


if __name__ == '__main__':
    main()
