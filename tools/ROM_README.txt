Pikmin e-Reader: original level menus with persistent progress, in English

Pikmin 2 - Plucking Pikmin.gba   = Plucking Pikmin, 60 levels
Pikmin 2 - Marching Pikmin.gba   = Marching Pikmin, 60 levels
Pikmin 2 - Connecting Pikmin.gba = Connecting Pikmin, 60 levels

Each ROM opens directly on the original Pikmin-and-flower level screen.
All text and the title, CLEAR, PAUSE and GAME OVER graphics are in English.
There is no separate pack selector. All 60 levels are accessible.

Controls
--------
Up/down: select one of the three Pikmin in the highlighted column.
Left/right: move to the previous/next column, keeping the same row.
Moving beyond a page's last column opens the next page of 30 levels.
Moving left from the first column wraps to the final column (levels 58-60).
Hold left/right to keep moving across columns.
A: start the selected level.
Plucking and Marching show an introduction: press A again to start playing.
Connecting has a longer opening transition; allow it to finish.
L + R + Select: return to the original level menu at your selected column.
B does not open the obsolete card scanner from the level menu.
Normal gameplay controls are unchanged.

All 60 levels are shown unlocked (bright); the raised Pikmin marks the
selected level. Left/right play the same sounds as up/down.

Saves
-----
Completed levels are saved automatically in a standard 32 KiB SRAM .sav file.
Confirm the clear/result screen and return to the level menu before closing.
Flowers on the original screen show completed levels, including after a
restart or column change. The last selected column and row are remembered.

Existing .sav files from the previous pack-selector builds are compatible.
Battery saves from the first native-menu release are also compatible.
Keep the same ROM/save base filename and the emulator's usual save directory.
Because these ROM filenames have changed, rename the existing `.sav` to use
the new ROM filename too if your emulator derives save names from ROM names.
For example, rename `PikminPlucking.sav` to
`Pikmin 2 - Plucking Pikmin.sav`.
After updating, start the ROM fresh rather than resuming an old emulator save
state: an old state contains the previous game code and can restore its bugs.
Only completed levels are saved, not the position inside an unfinished puzzle.
Emulator save states can suspend a puzzle, but older-version save states are
not a replacement for the compatible battery .sav files.
To erase progress, close the emulator and rename or remove that ROM's .sav.

Implementation and verification
-------------------------------
The original game draws the menu, cursor, Pikmin, and flowers. The cartridge
changes only the card's puzzle data and menu cursor when you change columns.
The running firmware, display and music are preserved. Connecting's native
menu-song start is skipped during these live transitions.
On boot it restores saved flags before the native game redraws its menu.
Left/right column changes are enabled only in the native level-menu loops.

The obsolete e-Reader flash-write call after a level clear is bypassed:
SRAM handles saving, and the game returns normally to its level menu.
This fixes the memory-error screen in the first native-menu release.

Validation uses mGBA commit 685023e05d90d87050fb357f46f7bd2d907083f5.
The included test scripts exercise all 180 level entries, both pages,
row preservation, wrapping, the return shortcut, and actual first-level
clears in each game, return to the menu, starting a different level without
a reset, cold reloads and flower redraws. Additional tests check continuous
music and absence of full-screen flashes during column and page changes.
Test reports are included in build/native-verification in the bundle.
Physical hardware and other emulators have not been tested.

The source builder and Italian guide are included. Rebuilding requires your
original Japanese e-Reader ROM, your Pikmin 2 (Japan) disc image (.iso or
.rvz), and the 60 .raw cards. No emulator save states are needed: the builder
extracts the minigame programs from the disc and emulates the GameCube upload.
The SHA-256 hashes of these ROMs are listed in manifest.json.
