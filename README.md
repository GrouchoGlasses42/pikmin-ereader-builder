# Pikmin e-Reader Builder

The Japanese version of Pikmin 2 for the GameCube has three Game Boy Advance
(GBA) minigames: **Plucking Pikmin**, **Marching Pikmin** and
**Connecting Pikmin**. The GameCube sent each minigame through the link cable to
a GBA with the Card e-Reader+. Each e-Reader card added three levels. When you
scanned a new card, the minigame removed the levels of the previous card.

This project makes a standalone GBA ROM for each minigame. Each ROM has these
properties:

- It has all 60 levels on the original level screen. All levels show as
  unlocked.
- All text and graphics are in English.
- It saves the completed levels in a usual 32 KiB `.sav` file.
- It operates without a GameCube, card scans or emulator save states.

**Make the ROMs in your browser: <https://grouchoglasses42.github.io/pikmin-ereader-builder/>**

The page operates only in your browser. It does not send your files to a
server. This repository and the page do not contain game files. They contain
only screenshots. You must supply your files.

| Plucking | Marching | Connecting |
| :---: | :---: | :---: |
| <img src="web/screenshots/plucking-menu.png" width="360" alt="Plucking Pikmin: the level menu"> | <img src="web/screenshots/marching-menu.png" width="360" alt="Marching Pikmin: the level menu"> | <img src="web/screenshots/connecting-menu.png" width="360" alt="Connecting Pikmin: the level menu"> |
| <img src="web/screenshots/plucking-level.png" width="360" alt="Plucking Pikmin: a completed level"> | <img src="web/screenshots/marching-level.png" width="360" alt="Marching Pikmin: a level"> | <img src="web/screenshots/connecting-level.png" width="360" alt="Connecting Pikmin: a level"> |

## Necessary files

1. **The Card e-Reader+ ROM (Japan).** The No-Intro name is
   `1123 - Card e-Reader+ (Japan).gba` (8 MiB).
2. **The files `pp1.dwn`, `pp2.dwn` and `pp3.dwn`** from your Pikmin 2 disc
   (Japan, GPVJ01). These files are the three minigames that the GameCube sends
   to the e-Reader. Use Dolphin to extract the files:
   1. Right-click the game. Click **Properties**.
   2. Click the **Filesystem** tab. Expand `user/Ebisawa/card_e_reader`.
   3. Right-click `pp1.dwn`. Click **Extract File...**. Select a folder for
      the file.
   4. Do step 3 again for `pp2.dwn` and `pp3.dwn`.
3. **The 60 Pikmin level cards** (12-A001 to 12-C020). The easiest procedure is
   to use the No-Intro *Nintendo - Game Boy Advance (e-Cards)* archive. Add the
   full `.zip` file to the page. The page uses only the 60 Pikmin cards.

## Procedure

1. Open the page.
2. Add the necessary files. You can add files, folders or `.zip` files in any
   order.
3. Make sure that the page shows all the files as found.
4. Click **Make the ROMs**. The procedure takes approximately 15 seconds.
5. Download the three ROMs (16 MiB each).

With the same files, the page always makes the same ROMs, byte for byte. If
your ROMs are the same as the reference ROMs, the page shows this.

## Controls

| Button | Function |
| --- | --- |
| Up or down | Select a level in the column. |
| Left or right | Select the previous or the next column. Hold the button to move fast. |
| A | Start the level. In Plucking and Marching, push A again after the preview. |
| L + R + Select | Go back to the level screen. |

The game controls are the original controls. Keep the `.sav` file in the same
folder as the ROM. The `.sav` file must have the same name as the ROM.

## How the builder operates

The e-Reader firmware runs the minigames, which are Z80 programs. The builder
runs the firmware in the mGBA emulator. The page uses mGBA compiled to
WebAssembly. The builder does these steps:

1. It emulates the GameCube side of the link cable. It sends each `.dwn` file
   to the e-Reader, as Pikmin 2 does. The firmware examines the program, saves
   it and starts it.
2. It scans the 20 cards of each minigame. After each scan, it records the
   state of the GBA.
3. It makes a ROM from the e-Reader firmware, a small ARM loader and the 20
   recorded states.

The loader starts the minigame on its level screen. When you select a
different column, the loader replaces the levels. The loader saves the
completed levels in SRAM. It also replaces the Japanese graphics with English
graphics.

The English text uses glyphs with two letters each. These glyphs replace kanji
that the minigames do not use in the fonts of the firmware. Thus each English
text has the same length in bytes as the Japanese text. For more data, refer
to [TECHNICAL.md](TECHNICAL.md) and [tools/README.md](tools/README.md).

We tested the ROMs in mGBA and on the Analogue Pocket.

## Make the ROMs from the source code

The page in `docs/` is a single file that contains all the necessary code. You
can also make the same ROMs with the Python tools. You must have Python 3,
pyelftools, Pillow, Clang with the ARM assembler, CMake and Ninja.

1. Download the mGBA source code. Make the mGBA library:

   ```sh
   git clone https://github.com/mgba-emu/mgba && cd mgba
   git checkout 685023e05d90d87050fb357f46f7bd2d907083f5
   cmake -B build -G Ninja -DBUILD_QT=OFF -DBUILD_SDL=OFF -DBUILD_GL=OFF -DBUILD_GLES2=OFF \
     -DBUILD_GLES3=OFF -DBUILD_STATIC=ON -DBUILD_SHARED=OFF -DM_CORE_GB=OFF -DUSE_FFMPEG=OFF \
     -DUSE_PNG=OFF -DUSE_LIBZIP=OFF -DUSE_MINIZIP=OFF -DUSE_SQLITE3=OFF -DUSE_LUA=OFF \
     -DUSE_LZMA=OFF -DUSE_ELF=OFF -DUSE_EDITLINE=OFF -DUSE_DISCORD_RPC=OFF \
     -DUSE_FREETYPE=OFF -DUSE_JSON_C=OFF
   cmake --build build
   ```

2. Put your files in an input folder:

   ```text
   input/
   ├── 1123 - Card e-Reader+ (Japan).gba   (the name is not important)
   ├── Pikmin 2 (Japan).iso      (or .rvz: install zstandard with "pip install zstandard")
   ├── PikminPlucking/           20 cards, 12-A001 to 12-A020
   ├── PikminParts/              20 cards, 12-B001 to 12-B020
   └── PikminPath/               20 cards, 12-C001 to 12-C020
   ```

3. Run this command:

   ```sh
   python tools/compile_from_cards.py ./input /path/to/mgba/build ./output
   ```

The Python tools read the `.dwn` files directly from the disc image. To make
the web page again, refer to [tools/README.md](tools/README.md).

## Credits

- Emulator: [mGBA](https://github.com/mgba-emu/mgba) by Jeffrey Pfau (MPL-2.0).
  Refer to [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- Pikmin, Card e-Reader and Game Boy Advance are trademarks of Nintendo. This is
  an unofficial fan project. Nintendo does not endorse this project.
