# Pikmin e-Reader Builder

Pikmin 2 for the GameCube (Japan) came with three Game Boy Advance minigames that
were sent to the Card e-Reader+ through the link cable, with level packs on
e-Reader cards: **Plucking Pikmin**, **Marching Pikmin** and **Connecting Pikmin**.
Each card held 3 levels, and scanning a card replaced the previous ones.

This project turns each minigame into a standalone GBA ROM:

- all 60 levels in one ROM, on the game's own level screen (all shown unlocked);
- translated into English, text and graphics;
- completed levels saved to a normal 32 KiB `.sav`;
- no GameCube, e-Reader scanning or emulator save states needed.

**Build them in your browser: <https://grouchoglasses42.github.io/pikmin-ereader-builder/>**

| Plucking | Marching | Connecting |
| :---: | :---: | :---: |
| <img src="web/screenshots/plucking-menu.png" width="360" alt="Plucking Pikmin: level menu"> | <img src="web/screenshots/marching-menu.png" width="360" alt="Marching Pikmin: level menu"> | <img src="web/screenshots/connecting-menu.png" width="360" alt="Connecting Pikmin: level menu"> |
| <img src="web/screenshots/plucking-level.png" width="360" alt="Plucking Pikmin: a cleared level"> | <img src="web/screenshots/marching-level.png" width="360" alt="Marching Pikmin: a level"> | <img src="web/screenshots/connecting-level.png" width="360" alt="Connecting Pikmin: a level"> |

Everything runs locally in the page; nothing is uploaded. No game files are
included in this repository or the page (only screenshots): you supply your own.

## What you need

1. **The Card e-Reader+ ROM (Japan)**: `1123 - Card e-Reader+ (Japan).gba` in
   No-Intro sets, 8 MiB.
2. **`pp1.dwn`, `pp2.dwn`, `pp3.dwn`** from your Pikmin 2 (Japan, GPVJ01) disc.
   They are the three minigames the GameCube sends to the e-Reader. In Dolphin:
   right-click the game, **Properties**, **Filesystem** tab, expand
   `user/Ebisawa/card_e_reader`, then right-click each file and **Extract File...**
3. **The 60 Pikmin level cards** (12-A001 to 12-C020). Easiest: the No-Intro
   *Nintendo - Game Boy Advance (e-Cards)* archive. Drop the whole `.zip` on the
   page; it reads only the 60 Pikmin cards and ignores the rest.

The page recognises every file by its content and shows which cards are still
missing. Building takes about 15 seconds and gives three 16 MiB ROMs. With the
same files, everyone gets byte-identical ROMs; the page says when yours match
the reference build.

## Controls

| Button | Action |
| --- | --- |
| Up / Down | Choose a level in the current column |
| Left / Right | Previous / next column (hold to scroll) |
| A | Start the level (Plucking and Marching: A again after the preview) |
| L + R + Select | Return to the level screen |

Gameplay controls are the originals. Keep the `.sav` next to the ROM with the
same base name.

## How it works

The e-Reader firmware runs the minigames, which are Z80 programs, through its
built-in interpreter. The builder runs the firmware in mGBA (compiled to
WebAssembly for the page):

1. It emulates the GameCube side of the link cable and uploads each `.dwn`
   exactly as Pikmin 2 does. The firmware verifies, saves and starts it.
2. It scans each of the 20 cards of a game and captures the machine state with
   the levels installed.
3. It builds a ROM from the e-Reader firmware, a small ARM loader and the 20
   captures. The loader starts the game on its own level screen, swaps the
   level records when you change column, saves completions to SRAM, and swaps
   in the English graphics.

The English text uses two-letter glyphs drawn over rarely used kanji in the
firmware's fonts, so every line fits where the Japanese was. See
[TECHNICAL.md](TECHNICAL.md) for the details and [tools/README.md](tools/README.md)
for the build scripts.

Tested in mGBA; not yet on real hardware.

## Building from source

The page in `docs/` is self-contained. The same ROMs can be built with Python:

```sh
# Python 3, pyelftools, Pillow; Clang with the ARM assembler; CMake and Ninja.
git clone https://github.com/mgba-emu/mgba && cd mgba && git checkout 685023e05d90d87050fb357f46f7bd2d907083f5
cmake -B build -G Ninja -DBUILD_QT=OFF -DBUILD_SDL=OFF -DBUILD_GL=OFF -DBUILD_GLES2=OFF \
  -DBUILD_GLES3=OFF -DBUILD_STATIC=ON -DBUILD_SHARED=OFF -DM_CORE_GB=OFF -DUSE_FFMPEG=OFF \
  -DUSE_PNG=OFF -DUSE_LIBZIP=OFF -DUSE_MINIZIP=OFF -DUSE_SQLITE3=OFF -DUSE_LUA=OFF \
  -DUSE_LZMA=OFF -DUSE_ELF=OFF -DUSE_EDITLINE=OFF -DUSE_DISCORD_RPC=OFF \
  -DUSE_FREETYPE=OFF -DUSE_JSON_C=OFF
cmake --build build
```

Put your files in an input folder:

```text
input/
├── 1123 - Card e-Reader+ (Japan).gba   (any name)
├── Pikmin 2 (Japan).iso      (or .rvz, which needs `pip install zstandard`)
├── PikminPlucking/           20 cards, 12-A001 to 12-A020
├── PikminParts/              20 cards, 12-B001 to 12-B020
└── PikminPath/               20 cards, 12-C001 to 12-C020
```

Then run:

```sh
python tools/compile_from_cards.py ./input /path/to/mgba/build ./output
```

The command-line builder reads the `.dwn` files directly from the disc image.
Rebuilding the web page is described in [tools/README.md](tools/README.md).

## Credits

- Emulation: [mGBA](https://github.com/mgba-emu/mgba) by Jeffrey Pfau (MPL-2.0), see
  [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- Pikmin, Card e-Reader and Game Boy Advance are trademarks of Nintendo. This is
  an unofficial fan project, not affiliated with or endorsed by Nintendo.
