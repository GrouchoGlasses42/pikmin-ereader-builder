# Technical description

This document describes how the builder makes the ROMs. For the procedure, refer
to [README.md](README.md). For the scripts, refer to
[tools/README.md](tools/README.md).

## 1. Input files

| File | Contents |
| --- | --- |
| Card e-Reader+ ROM (Japan) | The e-Reader firmware (8 MiB, game code `PSAJ`). It contains a Z80 interpreter that runs the minigames. |
| `pp1.dwn`, `pp2.dwn`, `pp3.dwn` | The three minigame programs. They are on the Pikmin 2 (Japan) disc in `/user/Ebisawa/card_e_reader/`. |
| 60 `.raw` cards | The level data. Each minigame has 20 cards. Each card has three levels. |

| ROM | Minigame | Cards | `.dwn` file |
| --- | --- | --- | --- |
| `Pikmin 2 - Plucking Pikmin.gba` | Plucking Pikmin | 12-A001 to 12-A020 | `pp1.dwn` |
| `Pikmin 2 - Marching Pikmin.gba` | Marching Pikmin | 12-B001 to 12-B020 | `pp2.dwn` |
| `Pikmin 2 - Connecting Pikmin.gba` | Connecting Pikmin | 12-C001 to 12-C020 | `pp3.dwn` |

In the scripts, `PikminParts` is Marching Pikmin and `PikminPath` is
Connecting Pikmin.

Each `.dwn` file has a header with a CRC-32 (seed `0xAA478422`, bytes 4 to the
end, no final XOR). After the header, the file contains the program in VPK0
compression.

## 2. Procedure of the builder

The builder runs the firmware in mGBA. It does these steps for each minigame.

### 2.1 Send the program

The e-Reader receives programs from the GameCube through the JOY Bus. To start
the reception, the builder selects つうしん and then ゲームキューブとつうしん in
the e-Reader menu. Then it does the GameCube side of the transfer, as Pikmin 2
does:

1. Send a reset. Read the game code `PSAJ`. Write the game code back.
2. Write the file size, rounded up to a multiple of 4. Read the size back.
3. Write the file in little-endian 32-bit words. Fill the last word with zeros.

The SIO interrupt handler of the firmware (`0x0803A844`) receives the data.
The firmware examines the CRC, saves the program and starts it. The builder
records the state on the level menu. This state replaces a state from a real
GameCube.

### 2.2 Scan the cards

For each card, the builder loads the state of step 2.1 and scans the card
through the e-Reader emulation of mGBA. When the minigame has installed the
three levels, the builder records the state. The record occurs immediately
before the VBlank wait of the firmware (`0x08053BB4`). Thus the record does not
depend on the BIOS implementation of mGBA. Each minigame has 20 recorded
states.

### 2.3 Make the ROM

The builder makes a ROM of 16 MiB:

| ROM offset | Contents |
| --- | --- |
| `0x000000` | The e-Reader firmware (8 MiB), with changes to the entry point, the VBlank wait and the fonts. |
| `0x800000` | The loader (`tools/native_loader.s`). |
| `0x800C00` | The VBlank hook. |
| `0x801000` | The addresses of the completion flags, the save identifier and the SRAM signature. |
| `0x801100` | The cursor addresses, the menu PCs and the addresses of the level records. |
| `0x802000` | The graphics table (refer to section 5). |
| `0x810000` | The 20 recorded states, `0x61000` bytes each. |

## 3. Functions of the loader

The loader starts the minigame from a recorded state. It does not use an
emulator save state. The changed VBlank wait calls these functions one time in
each frame.

### 3.1 Level menu

The original level menu has positions for 60 levels in two pages of ten
columns. Each column is one card with three levels. The loader adds these
controls:

| Button | Function |
| --- | --- |
| Up or down | Select one of the three levels in the column (original function). |
| Left or right | Select the previous or the next column. The selection goes to the next page after the last column. From the first column, it goes to the last column. |
| A | Start the level (original function). |
| L + R + Select | Load the recorded state of the column again. |

The loader reads the Z80 program counter of the interpreter (`0x03003E14`).
It changes the column only when this value is a menu loop. Thus left and right
operate as usual in a level.

When you select a different column, the loader copies only the three level
records of that card. The firmware, the display, the timers and the music
continue. Then the loader sets the Z80 program counter to a small stub at
`0xF400`. This stub calls the original menu routine, which shows the menu
again.

If you hold left or right, the loader moves one column. After 20 frames, it
moves one more column every 6 frames. SRAM `0x7083` contains the counter.

Left and right play the sounds of up and down. Two more stubs contain a call
to the sound function of the e-Reader (`RST 0`, `8D`). The stub at `0xF406`
plays sound `0x17` (up). The stub at `0xF40D` plays sound `0x18` (down). Each
stub then goes to `0xF400`. At start, the loader uses `0xF400`, so there is no
sound.

### 3.2 Saved results

The original minigames save results in the flash memory of the e-Reader. The
ROMs use 32 KiB of SRAM. The completion flags are at these addresses:

| Minigame | Address | Format |
| --- | --- | --- |
| Plucking | `0x0200F33C` | 8 bytes, one bit for each level |
| Marching | `0x0200C36B` | 8 bytes, one bit for each level, and one more copy |
| Connecting | `0x0200DD9D` | One byte for each level, and one more copy as bits |

Each frame, the loader copies new flags to SRAM. When it loads a recorded state,
it writes the saved flags back before the menu shows. Thus the original flowers
show the completed levels.

| SRAM offset | Contents |
| --- | --- |
| `0x7000` to `0x7003` | Identifier of the minigame and version |
| `0x7010` to `0x704B` | 60 completion bytes (0 or 1) |
| `0x7080` to `0x7082` | Last column, row and button state |
| `0x7083` | Counter for held left or right |

## 4. Changes to the minigames

The builder changes these bytes in each recorded state:

- The flash write after a completed level (`CF 1C`) is replaced with two NOPs.
  The SRAM save replaces it. The original write shows a memory error screen.
- In the level menu, B does not open the card scanner.
- The level menu does not darken the other columns. The original menu darkens
  all columns except the current card (BLDCNT brightness decrease, BLDY 7). The
  builder clears the target layers of BLDCNT at each menu setup: Plucking
  `0xE874`, `0xE948`, `0xEA69`, `0xEB3E`; Marching `0xBBAE`, `0xBC82`,
  `0xBDA3`, `0xBE78`; Connecting `0xD769`.
- Connecting does not start its menu music again when the column changes.
- The text is in English (refer to section 5).

The white frame of the column is removed. The raised Pikmin shows the selected
level.

## 5. English translation

### 5.1 Text

The JP firmware shows only double-byte Shift-JIS characters. It has two fonts:

| Font | Glyph records | Glyph size | Use |
| --- | --- | --- | --- |
| Small | `0x5154C0` | 10 × 10 pixels | Menus, messages, Connecting hints |
| Large | `0x4E6C18` | 12 × 12 pixels | Plucking and Marching text in levels |

Each glyph record has the 16-bit code and then the 16-bit rows of the glyph.
ASCII characters do not show correctly. Full-width Latin letters are two times
too wide. Thus the builder replaces 134 rarely used level-2 kanji (from
`0x9C40`) in the two fonts. Each new glyph shows two letters, for example "Pi"
or "ck". A hand-drawn alphabet of 4 × 7 pixels supplies the letters.

Two bytes then show two letters. Thus each English text fits in the space of
the Japanese text, and the programs do not change. The digits that a minigame
writes into a counter keep their positions. The cells for an icon also keep
their positions.

The minigames put each centered message at a fixed position for the Japanese
length. The builder adds spaces of half a cell before the English text. Thus
the English text is at the center of the original text. Lists, counters and
text with icons do not change position.

`tools/translation.py` contains the alphabet and the 57 texts. Before the
builder changes a text, it examines the original bytes.

### 5.2 Graphics

The titles, CLEAR, PAUSE and GAME OVER are graphics. The minigames make some of
these graphics from layers during operation. Thus the loader does not change
the sources. Each frame, it examines VRAM for a known Japanese graphic. It
calculates the checksum of one probe tile first. If the probe matches, it
calculates the checksum of the full graphic. If the graphic matches, the loader
writes the English tiles. The checksum is `h = rotl(h, 5) xor word`.

The graphics table at `0x802000` has one entry for each graphic: the VRAM
address, the length, the checksum, the address of the English tiles, the probe
offset and the probe checksum. If the address of the English tiles is 0, the
loader writes zeros. The column frame uses this function.

The table contains only checksums of the Japanese graphics.
`tools/make_translation_gfx.py` made the English graphics one time. The builder
copies this data from `tools/translation_gfx.py`. The titles are "Plucking",
"Marching" and "Connecting".

### 5.3 Text that is not translated

Each Marching card contains the name of a Pikmin 2 treasure. The minigames do
not show these names. Plucking showed no GAME OVER screen during the tests.
Thus Plucking has no entry for GAME OVER.

## 6. Verification

The tests used mGBA commit `685023e05d90d87050fb357f46f7bd2d907083f5`:

- All 180 levels started from the level menu, with the column and row
  controls.
- The tests examined the two pages, the row position, the column wrap and
  L + R + Select.
- The first level of each minigame was completed with usual controls. Then the
  menu showed again, and a level of a different column started without a reset.
- The completion flags stayed after a restart of the emulator. The flowers
  showed correctly on the two pages.
- During column and page changes, the tests found no forced blank and no
  flash. A column change and an up or down push gave the same audio. Thus the
  music did not start again. The column change also played the menu sound.
- The page and the Python tools made the same ROMs, byte for byte.

The ROMs also operate on the Analogue Pocket.
