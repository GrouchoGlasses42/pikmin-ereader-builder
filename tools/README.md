# Tools

These tools make the ROMs from your files. They do not download game files.
For a description of the procedure, refer to [../TECHNICAL.md](../TECHNICAL.md).

## Requirements

- Python 3, Pillow and pyelftools.
- Clang with the ARM assembler.
- CMake and Ninja.
- The mGBA source code, commit `685023e05d90d87050fb357f46f7bd2d907083f5`.
- For `.rvz` disc images: the Python module `zstandard`.

## Make the ROMs with one command

1. Make the static mGBA library:

   ```sh
   cmake -S /path/to/mgba -B /path/to/mgba/build -G Ninja \
     -DBUILD_QT=OFF -DBUILD_SDL=OFF -DBUILD_GL=OFF \
     -DBUILD_GLES2=OFF -DBUILD_GLES3=OFF \
     -DBUILD_STATIC=ON -DBUILD_SHARED=OFF -DM_CORE_GB=OFF \
     -DUSE_FFMPEG=OFF -DUSE_PNG=OFF -DUSE_LIBZIP=OFF \
     -DUSE_MINIZIP=OFF -DUSE_SQLITE3=OFF -DUSE_LUA=OFF \
     -DUSE_LZMA=OFF -DUSE_ELF=OFF -DUSE_EDITLINE=OFF \
     -DUSE_DISCORD_RPC=OFF -DUSE_FREETYPE=OFF -DUSE_JSON_C=OFF
   cmake --build /path/to/mgba/build
   ```

2. Put the input files in a folder, as the main README shows.
3. Run this command:

   ```sh
   python tools/compile_from_cards.py ./input /path/to/mgba/build ./output
   ```

The command uses a temporary folder. It does not overwrite files in the output
folder. It writes the three ROMs, `README.txt` and `manifest.json`. The
manifest contains the SHA-256 of each ROM.

You can also supply three `.ss0` states from a real GameCube transfer instead of
the disc image. Then the command does not use the disc image.

## Do the steps one at a time

Run these commands in a folder that contains the e-Reader ROM and the three
card folders:

```sh
python tools/build_harness.py /path/to/mgba/build
python tools/extract_disc.py "/path/to/Pikmin 2 (Japan).rvz" .
python tools/make_boot_states.py
python tools/capture_packs.py
python tools/build_native_roms.py
python tools/verify_native_roms.py
python tools/verify_menu_transitions.py
```

`build_native_roms.py` writes the ROMs to `native-roms/`.

## Scripts

| Script | Function |
| --- | --- |
| `build_harness.py` | Compiles `harness.c` with the mGBA library. The harness runs the emulator from text commands. |
| `gcdisc.py` | Reads the files of a GameCube `.iso`, `.gcm` or `.rvz` disc image. |
| `extract_disc.py` | Writes `pp1.dwn`, `pp2.dwn` and `pp3.dwn` from the disc image. It examines the CRC-32 and the SHA-256 of each file. |
| `make_boot_states.py` | Sends each `.dwn` file to the e-Reader with the `joysend` command of the harness. It records the state on the level menu. |
| `capture_packs.py` | Scans each card and records the state before the VBlank wait (`0x08053BB4`). |
| `build_native_roms.py` | Makes the ROMs from the firmware, the loader and the recorded states. It also applies the changes of TECHNICAL.md section 4. |
| `build_roms.py` | Contains the ARM assembler helper. It also contains an older ROM format with a separate card selector. |
| `native_loader.s`, `loader.s` | The ARM loader of the ROMs, and the older loader. |
| `translation.py` | The English text, the alphabet and the font changes. |
| `translation_gfx.py` | The English graphics and the checksums of the Japanese graphics. `make_translation_gfx.py` writes this file. |
| `make_translation_gfx.py` | Makes the English graphics. It uses Pillow and the macOS font Arial Rounded Bold. Use it only when you change the graphics. |
| `compile_from_cards.py` | Runs all the steps with one command. |
| `verify_native_roms.py` | Starts all 180 levels from the menu. It completes the first level of each minigame and examines the saved results. |
| `verify_menu_transitions.py` | Examines the audio and the image during column and page changes. |
| `verify_progress.py`, `verify_roms.py` | Older tests of the saved results and of the older ROM format. |
| `build_web.py` | Makes the web page (`docs/index.html`) and its files. |
| `test_web_build.mjs` | Runs the page code in Node.js. It compares the ROMs with the Python ROMs. |
| `test_web_page.mjs` | Runs the page in headless Chrome. It adds the files, makes the ROMs and compares the downloads. |

## Make the web page

The page `docs/index.html` contains all the necessary code. GitHub Pages
publishes it. Its sources are `web/page.html` (layout), `web/app.js` (user
interface) and `web/builder.js` (procedure). The page uses the harness compiled
to WebAssembly.

1. Install Emscripten (emsdk). Make the mGBA library for WebAssembly:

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
   ```

2. Make the page. The second argument is an output folder of
   `compile_from_cards.py`. The page uses its SHA-256 values as the reference
   ROMs.

   ```sh
   python tools/build_web.py /path/to/mgba/build-wasm /path/to/output
   ```

3. Do the tests:

   ```sh
   node tools/test_web_build.mjs INPUT_FILES_OR_FOLDERS...
   node tools/test_web_page.mjs SCREENSHOT_FOLDER INPUT_FILES...
   ```

   To do the test on the published page, set `PAGE_URL` to its address.

### Conditions for the same ROMs

The page and the Python tools make the same ROMs only with these conditions:

- Make mGBA with `ENABLE_DEBUGGERS=ON`. Without this option, mGBA does not
  increase its global cycle counter. The recorded states contain this counter.
- Use the harness of this repository. The e-Reader scanner of mGBA reads
  approximately 120 bytes after the end of its `dots` buffer. The harness adds
  zeros after the buffer. Without the zeros, the WebAssembly memory supplies
  different values. `joysend` also fills the last word with zeros.

### How the page reads .zip files

The page reads the directory of each `.zip` file first. It opens only the
entries that are necessary:

- Entries with the size and the CRC-32 of a necessary file (`wanted` in
  `web/config.json`).
- `.zip` files in a `.zip` file, to four levels. The page reads stored entries
  in place, at all sizes. It extracts compressed entries to 64 MB.
- Entries with the name of a Pikmin card, a `.dwn` file or an e-Reader ROM.

The page operates with stored entries, deflated entries and ZIP64. It shows a
message for encrypted, Deflate64 or LZMA entries. A file that the page
identifies by its SHA-256 always replaces a file that the page identifies by
its name.
