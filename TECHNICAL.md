# Pikmin 2 e-Reader GBA ROMs: what was built

## Goal

The supplied GameCube-to-GBA states contain the three Pikmin 2 e-Reader
minigame programs, while the 60 `.raw` e-Reader cards contain the level data:
20 cards per game, with three levels per card. The aim was to make three
ordinary GBA ROMs that include all 60 levels of one minigame, without requiring
a GameCube transfer, manual card scanning, or emulator save-state loading.

The final outputs are:

| ROM | Minigame | Original card series |
| --- | --- | --- |
| `Pikmin 2 - Plucking Pikmin.gba` | Plucking Pikmin | A001–A020 |
| `Pikmin 2 - Marching Pikmin.gba` | Marching Pikmin | B001–B020 |
| `Pikmin 2 - Connecting Pikmin.gba` | Connecting Pikmin | C001–C020 |

`PikminParts` is Marching Pikmin; `PikminPath` is Connecting Pikmin.

## Building the level library

For every supplied card, mGBA boots the Japanese Card e-Reader+ firmware with
the matching GameCube-transferred state. The card is scanned through mGBA's
e-Reader interface and the resulting GBA state is captured after the game has
decoded and installed the three levels.

This produces 20 memory captures for each game. Each capture includes the
minigame program, native graphics, menu state, and the three puzzles supplied
by its card. The final ROM stores all 20 captures. The original e-Reader ROM,
input states, and raw cards are not changed.

## Original menu instead of a custom selector

An earlier build used a custom pack selector. The final build opens directly
on the games' native Pikmin-and-flower level screen.

The native screen always has positions for 60 levels, but the original game
normally makes only the three levels from the scanned card usable. The cartridge
adds column navigation:

| Control | Result |
| --- | --- |
| Up / Down | Select one of the three Pikmin in the current column |
| Left / Right | Select the previous or next card column |
| A | Start the selected level |
| L + R + Select | Return to the native level menu |

There are two pages of ten columns. Each column represents a card and contains
three levels. Moving past the end changes page; moving left from the first
column wraps to the final column.

The cartridge identifies the native menu loops using the e-Reader interpreter's
Z80 program counter. This prevents left/right inputs inside a puzzle from
changing levels. A small Z80 stub is inserted into unused game RAM to redraw
the original menu after a column change, keeping the game's native cursor,
Pikmin, and flower graphics.

## Progress saving

The original card games expect e-Reader flash storage. The final ROMs instead
use standard 32 KiB GBA SRAM, producing normal emulator `.sav` files.

The completed-level data was located in native game RAM:

| Game | Address | Representation |
| --- | --- | --- |
| Plucking | `0x0200F33C` | Eight-byte bitset |
| Marching | `0x0200C36B` | Eight-byte bitset, plus a serialized mirror |
| Connecting | `0x0200DD9D` | One byte per level, plus a serialized bitset |

The patched VBlank wait routine checks those values continuously and copies any
new completion to SRAM. At a boot, return shortcut, or column transition, it
restores saved progress into the game's RAM before the native menu redraws.
The original flowers therefore show completed levels directly.

SRAM offsets `0x7000`–`0x7003` identify the game/version, `0x7010`–`0x704B`
store the 60 completion bytes, and `0x7080`–`0x7082` store the last selected
column, row, and key state. The high SRAM area avoids writes made by the
original firmware at lower addresses.

## Bugs found and fixed

The first native-menu version had two problems:

1. After clearing a level, the game wrote progress to its old e-Reader flash
   service. The new SRAM save had already succeeded, but the flash service
   opened a memory-error screen instead of returning to the menu.
2. Changing columns restored the entire captured GBA state. This caused a
   visible full-screen flash and restarted menu music.

The flash-write call is now bypassed because SRAM is the authoritative save.
After a clear, the game returns normally to the level screen and can start
another level without a reset.

Column changes now copy only the selected card's puzzle records, then update
the cursor, page data, and native menu continuation. The running firmware,
display state, timers, and audio are left in place. Connecting Pikmin also
skips its menu-song initialization on a live transition. This removes the
flash and music restart.

## Building without the GameCube save states

The original pipeline needed three mGBA states taken after a real GameCube
upload. These are no longer required. The Pikmin 2 (Japan) disc stores the
uploaded programs as `/user/Ebisawa/card_e_reader/pp1.dwn` (Plucking),
`pp2.dwn` (Marching) and `pp3.dwn` (Connecting); the bytes of each appear
verbatim in the matching original state at EWRAM `0x02027A1C`.

The Card e-Reader+ firmware receives them itself in つうしん → ゲームキューブ
とつうしん mode; no multiboot is involved. `tools/extract_disc.py` reads the
files from an ISO or RVZ, and `tools/make_boot_states.py` uses a new harness
command, `joysend`, to emulate the GameCube's JOY Bus upload with Pikmin 2's
handshake. The firmware saves the program, starts it, and the resulting
states are used by the unchanged capture and ROM build steps.

Comparison with the original states: the game's 64 KiB Z80 memory and the
installed level data of all 60 card captures are identical. One Plucking
flag at `0x0200F364` was already set in the original state (a card from
11–20 had been read earlier), and the captures now take it from each card.
The built ROMs open on pixel-identical menus, and the complete
`verify_native_roms.py` and `verify_menu_transitions.py` suites pass. ROM
hashes differ from the earlier release, but repeated builds from the same
inputs are byte-identical.

## All levels shown unlocked, and held left/right

The games dim every column except the scanned card's: each level-menu setup
sets BLDCNT to a brightness decrease (BLDY 7) on the background layers, and a
GBA window cuts the darkening out around the active column. Since every
column is playable here, the builder rewrites the BLDCNT value at each menu
setup so it has no target layers (`UNDIM` in `build_native_roms.py`):
Plucking `0xE874/0xE948/0xEA69/0xEB3E` and Marching
`0xBBAE/0xBC82/0xBDA3/0xBE78` (`LD HL,0x00C7`), Connecting `0xD769`
(`LD HL,0x00CE`, its menu dimming function). Other screens keep their effects.

Left/right previously required releasing the key between columns. The loader
now auto-repeats: a fresh press moves one column, and holding a direction for
20 menu frames moves another column every 6 frames. The counter is SRAM
`0x7083`, next to the existing column/row/key bytes. Holding right for two
seconds moves about twelve columns in Plucking and Marching, fewer in
Connecting, whose menu redraw takes longer.

Pressing A twice in Plucking and Marching is the games' own level preview and
was left as designed.

## Menu sounds and selector

Left/right column changes play the menu's own Up (0x17) and Down (0x18)
sounds. Each capture holds two 7-byte Z80 stubs after the redraw stub
(0xF406: `RST 0, 8D, 17 00` then `JP F400`; 0xF40D the same with 0x18), and
the loader enters through the left or right one on a column change; boot and
the return shortcut still enter at 0xF400, silently. The white column frame
is removed: its tiles are a `blank` entry in the graphics table, so the
loader clears them whenever the game loads them. The raised Pikmin marks the
selection. `verify_menu_transitions.py` compares each column change with an
Up/Down press at the same frame (same sound) to detect music restarts, and
checks that the column change adds about as much sound as that press.

## English translation

Text: the JP Card e-Reader+ prints only double-byte Shift-JIS, from two fonts
in its firmware (10x10 and 12x12 pixel cells; records at ROM 0x5154C0 and
0x4E6C18, each a 16-bit code followed by 16-bit bitmap rows). Plain ASCII
renders as garbage and full-width Latin is twice as wide as needed, so the
builder redraws 142 rarely used level-2 kanji (0x9C40 upwards) in both fonts
as two-letter glyphs ("Pi", "ck", " a"...) from a hand-drawn 4x7 alphabet.
Two bytes then show two letters, so every English string fits in place of
its Japanese original and nothing in the programs moves. Digits the games
write into counters and the cells an icon is drawn over keep their byte
offsets. `tools/translation.py` holds the alphabet and the 57 strings
(each checked against its original bytes before patching).

Graphics: the game titles, CLEAR, PAUSE and GAME OVER are pictures. Some are
assembled at runtime from layered data, so instead of patching their sources
the loader checks, once per frame, whether a known Japanese graphic is in VRAM
(a probe tile, then a checksum of the region) and overwrites it with the
English tiles. Only checksums of the Japanese graphics are stored. The English
art is rendered once by `tools/make_translation_gfx.py` into
`tools/translation_gfx.py`; builds just copy that data. Titles are
"Plucking", "Marching" and "Connecting".

Not translated: the treasure name each Marching card carries (ten Pikmin 2
treasures), which these games never display. Plucking showed no game-over
screen in testing, so it has no GAME OVER entry.

## Rebuilding

`tools/compile_from_cards.py` is the one-command builder. It requires an input
folder containing the Japanese e-Reader ROM, a Pikmin 2 (Japan) disc image
(`.iso`, `.gcm` or `.rvz`; the three original `.ss0` files are still accepted
instead), and the three 20-card `.raw` folders. It uses `capture_packs.py` to make
the captures and `build_native_roms.py` to produce these ROM names.

See the README for the input layout and commands. The builder verifies ROM
size and SHA-256 before copying outputs, and refuses to overwrite a finished
output directory.

## Verification performed

The final implementation was tested in mGBA commit
`685023e05d90d87050fb357f46f7bd2d907083f5`.

- All 180 level entries were opened using native row and column navigation.
- Both pages, row preservation, column wraparound, and the return shortcut
  were checked.
- The first level of every game was solved through normal input, then the
  game returned to its menu and started a different level without resetting.
- Completion saves were checked after a fresh emulator process, including
  native flower redraws and all 60 completion flags.
- Column and page changes were checked frame by frame for forced blanking and
  brightness flashes, and audio was compared to a no-input control to detect
  music restarts.
- A fresh build from the raw cards and supplied states was compared with the
  tested ROM outputs.

Physical GBA hardware and OpenEmu itself have not been tested. For OpenEmu,
open the updated ROM as a fresh session after replacing it; do not resume an
old emulator save state, because it embeds the old executable RAM state.
The battery save remains compatible, but because the final ROM filenames use
the `Pikmin 2 - ...` convention, rename a previous `.sav` to the same new base
filename if OpenEmu stores saves by ROM name.
