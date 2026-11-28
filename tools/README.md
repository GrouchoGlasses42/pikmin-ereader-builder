# Rebuilding

These tools build from the original
files in the parent directory; they do not download Nintendo software.

For a normal rebuild, use the single-command wrapper after preparing the input
layout described in the main README:

```sh
python tools/compile_from_cards.py ./input /path/to/mgba/build ./output
```

It uses a temporary directory, never overwrites an existing output file, and
produces the three ROMs plus `README.txt` and `manifest.json`. The individual
commands below are retained for inspecting the intermediate captures or running
the full verification suite.

Requirements: Python 3, Pillow, pyelftools, Clang with the ARM assembler,
CMake, Ninja, and the mGBA source tree. The tested mGBA revision is
`685023e05d90d87050fb357f46f7bd2d907083f5`.

Build a static mGBA core (the paths below are examples):

```sh
cmake -S /path/to/mgba -B /path/to/mgba/build -G Ninja \
  -DBUILD_QT=OFF -DBUILD_SDL=OFF -DBUILD_GL=OFF \
  -DBUILD_GLES2=OFF -DBUILD_GLES3=OFF \
  -DBUILD_STATIC=ON -DBUILD_SHARED=OFF -DM_CORE_GB=OFF \
  -DUSE_FFMPEG=OFF -DUSE_PNG=OFF -DUSE_LIBZIP=OFF \
  -DUSE_MINIZIP=OFF -DUSE_SQLITE3=OFF -DUSE_LUA=OFF \
  -DUSE_LZMA=OFF -DUSE_ELF=OFF -DUSE_EDITLINE=OFF \
  -DUSE_DISCORD_RPC=OFF -DUSE_FREETYPE=OFF -DUSE_JSON_C=OFF
cmake --build /path/to/mgba/build -j 8
```

Run these commands from the folder containing the original ROM and cards:

```sh
python tools/build_harness.py /path/to/mgba/build
python tools/extract_disc.py "/path/to/Pikmin 2 (Japan).rvz" .   # or .iso
python tools/make_boot_states.py
python tools/capture_packs.py
python tools/build_native_roms.py
python tools/verify_native_roms.py
python tools/verify_menu_transitions.py
```

`extract_disc.py` reads a GameCube .iso/.gcm or Dolphin .rvz (via
`gcdisc.py`; RVZ needs the `zstandard` module) and writes the three programs
the GameCube uploads, `/user/Ebisawa/card_e_reader/pp1-3.dwn`, as
`PikminPlucking.dwn`, `PikminParts.dwn`, `PikminPath.dwn`. Each is checked
against its header CRC32 (seed 0xAA478422 over bytes 4.., no final XOR) and a
pinned SHA-256.

`make_boot_states.py` replaces the GameCube: it boots the e-Reader firmware,
selects つうしん → ゲームキューブとつうしん, and runs the harness `joysend`
command. That plays the GameCube side of the JOY Bus exactly like Pikmin 2's
`CardEReader::CardE_uploadToGBA`: Reset, read "PSAJ", write it back (JOYSTAT
0x30), write the size rounded up to 4, read the echo, then write the file in
little-endian 32-bit words. The firmware's receiver is the SIO IRQ handler at
0x0803A844 (buffer at 0x02000000). After it saves and starts the program, the
state is saved at 0x08053BB6 and checked against the menu's Z80 PC and the
received program at EWRAM 0x02027A1C. The outputs are the `{game}.ss0` files
`capture_packs.py` expects. If those files are supplied instead,
`compile_from_cards.py` skips both steps.

`capture_packs.py` scans each original card, then captures immediately before
the firmware's VBlank wait at 0x08053bb4. Capture at this instruction boundary
avoids depending on mGBA's replacement BIOS implementation. The captures contain
the game's native memory contents; the cartridge launcher restores those
contents itself and does not call an emulator save-state API.

The launcher is one ARM/Thumb assembly section. `build_roms.py` provides the
assembler helper, resolving local ARM call/jump relocations and rejecting
unsupported relocations. The native-menu build's fixed ROM layout:

| ROM offset | Contents |
| --- | --- |
| 0x000000 | Supplied 8 MiB e-Reader firmware, with entry and wait-function patches |
| 0x800000 | Native-menu loader (`native_loader.s`) |
| 0x800C00 | Return-to-selector hook |
| 0x801000 | Per-game completion addresses, save identity, SRAM signature |
| 0x801100 | Native cursor addresses and menu wait PCs |
| 0x810000 | Twenty 0x61000-byte pack captures |
| 0xFA4000 | Padding to 16 MiB; no custom selector background |

`build_native_roms.py` writes the ROMs to `native-roms/` in the build root. Each embedded capture gets
a small Z80 redraw stub at virtual address 0xF400, and its saved Z80 PC is
redirected to that stub. Saved flags and cursor are restored before the native
menu redraw. The loader recognizes menu-only input via the interpreter's Z80
PC at 0x03003E14. SRAM offsets 0x7080–0x7082 hold column, row, and key state.
The original menu's B action is patched to avoid reopening the card scanner.

Column changes copy only the three puzzle records from the selected embedded
capture, keeping the live firmware, audio and video state. The native redraw
stub and Z80 caller continuation are updated for the destination page.
Connecting's menu-song initialization is skipped on live changes. Its eight
initial bytes still run at cold boot. Native flash-write services (`CF 1C`)
after completion are replaced with NOPs, because the SRAM hook already saves
progress; invoking the original service would enter the memory-error screen.

`verify_native_roms.py` checks all 180 entries using native column/row input,
wraparound and return navigation, actual first-level wins in all three games,
cold battery reloads, native flower redraws on both pages, and return from a
real clear followed by starting another column's level without resetting. Its output is
in `build/native-verification`. It uses temporary test saves.

`verify_menu_transitions.py` checks audio continuity against a no-input control
and records 25 frames around each column/page change to reject forced blanking
and brightness flashes. The audio comparison tolerates tiny bus-timing sample
differences, but rejects a restarted menu track.

The older pack-selector implementation remains in `loader.s`/`build_roms.py`.
The following two scripts verify that older variant:

`verify_roms.py` starts each generated ROM without loading a save state, selects
each pack through the launcher, and compares its three level screens against
the original firmware with the corresponding card capture. It also checks the
return shortcut. Intermediate save states only accelerate repeated test entry
into levels within an already booted pack; they are not required by the ROMs.

The results are smoke tests of level loading and menu transitions, not puzzle
solutions or physical-hardware certification. Small animation phase differences
are recorded as pixel mismatches rather than hidden.

`verify_progress.py` additionally tests each of the 180 completion flags using
controlled RAM writes and new emulator processes, verifies pack switching, and
solves the first puzzle in each game through normal controls before checking
the resulting battery file and cold reload. It uses temporary saves, never the
player's saves. Results are written to `build/completion/persistence-results.json`.

The cartridge uses standard 32 KiB SRAM. At offset 0x7000 it stores a four-byte
game/version ID; offsets 0x7010 through 0x704B contain 60 bytes (0 or 1).
The high offset avoids the original firmware's low-address flash writes.
The VBlank hook only writes newly set clear flags; pack restoration loads them
back into the native representation. Launcher dots read SRAM directly because
native menu graphics in the embedded captures initially show empty progress.
`build_roms.py` removes the original flash detection marker without changing
the firmware length and supplies the SRAM marker and per-game addresses.

## Browser builder (`web/`)

`docs/index.html` (published with GitHub Pages) is the user-facing builder: one
self-contained page with the harness compiled to WebAssembly. Users drop the
e-Reader ROM, `pp1-3.dwn` and the 60 cards, as files, folders or `.zip`
archives. Zips are read lazily: only the zip directory, then the entries
whose size and CRC-32 match a needed file (`wanted` in `config.json`), nested
zips (up to four levels; stored inner zips are read in place at any size,
compressed ones up to 64 MB are unpacked in memory, larger ones are reported), or names that look like a Pikmin card/`.dwn`/e-Reader
dump. A 700 MB No-Intro-style e-card collection with one zip per card is
handled in under a second. Stored and deflated entries are supported (via the
browser's `DecompressionStream`), as is ZIP64; encrypted, Deflate64 or LZMA
entries are reported. Files recognised by SHA-256 always take priority over
files placed by name; it runs the same command scripts
as `make_boot_states.py` and `capture_packs.py`, then ports
`build_native_roms.py` (`web/builder.js`). Its ROMs are byte-identical to the
Python build.

Sources: `web/page.html` (markup/CSS), `web/app.js` (UI), `web/builder.js`
(pipeline, also used by the Node test). Regenerate the page and assets with:

```sh
source /path/to/emsdk/emsdk_env.sh
emcmake cmake -S /path/to/mgba -B /path/to/mgba/build-wasm -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_FLAGS=-D_GNU_SOURCE -DHAVE_PTHREAD=OFF \
  -DBUILD_QT=OFF -DBUILD_SDL=OFF -DBUILD_GL=OFF -DBUILD_GLES2=OFF -DBUILD_GLES3=OFF \
  -DBUILD_STATIC=ON -DBUILD_SHARED=OFF -DM_CORE_GB=OFF -DUSE_FFMPEG=OFF -DUSE_PNG=OFF \
  -DUSE_LIBZIP=OFF -DUSE_MINIZIP=OFF -DUSE_SQLITE3=OFF -DUSE_LUA=OFF -DUSE_LZMA=OFF \
  -DUSE_ELF=OFF -DUSE_EDITLINE=OFF -DUSE_DISCORD_RPC=OFF -DUSE_FREETYPE=OFF \
  -DUSE_JSON_C=OFF -DUSE_ZLIB=OFF -DENABLE_SCRIPTING=OFF \
  -DENABLE_DEBUGGERS=ON -DENABLE_GDB_STUB=OFF
cmake --build /path/to/mgba/build-wasm
python tools/build_web.py /path/to/mgba/build-wasm /path/to/native-build-output
node tools/test_web_build.mjs INPUT_FILES_OR_FOLDERS...     # Node, compares SHA-256
node tools/test_web_page.mjs SHOT_DIR INPUT_FILES...       # headless Chrome, file://
```

The second `build_web.py` argument is an output folder of
`compile_from_cards.py`; its `manifest.json` hashes become the page's
"identical to the reference build" check.

Two things matter for identical output:

- `ENABLE_DEBUGGERS=ON`: mGBA only advances the global cycle counter, which is
  stored in save states, when debuggers are compiled in. The native build has
  it on.
- The harness pads mGBA's e-Reader `dots` buffer. Its scanline reader reads up
  to about 120 bytes past the end. Native `mmap` page padding returns zeros
  there; the WebAssembly heap would return stale bytes. `joysend` also sends
  explicit zero padding for the last word. Both changes leave native output
  unchanged.

## English translation

`translation.py` patches the firmware's two Shift-JIS fonts with dual-letter
glyphs and replaces each game's strings in place (see WHAT_WE_DID.md).
`build_native_roms.py` and the web builder apply the same patches;
`build_web.py` exports them to `web/config.json`.

Graphics: `translation_gfx.py` is generated data (English tiles plus probe and
full checksums of the Japanese graphics). Regenerate it with
`make_translation_gfx.py REFERENCE_STATES_DIR` (Pillow and macOS's Arial
Rounded Bold) after changing the artwork; the directory holds mGBA states with
each Japanese graphic on screen. The loader's `.Lgfx_swap` reads the table at
loader offset 0x2000.
