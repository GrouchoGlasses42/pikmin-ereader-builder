"""Recreate the GameCube-to-GBA boot states without a GameCube.

For each game this boots the Japanese Card e-Reader+ firmware in the harness,
selects つうしん -> ゲームキューブとつうしん, and plays the GameCube side of the
JOY Bus upload (the same handshake Pikmin 2 uses: "PSAJ" echo, size echo,
then the .dwn file in 32-bit words). The firmware verifies and saves the
program, starts it, and the state is saved on the game's level menu.

Inputs (in PIKMIN_BUILD_ROOT): the e-Reader ROM, build/harness, and the
three .dwn files written by extract_disc.py. Outputs: PikminPlucking.ss0,
PikminParts.ss0, PikminPath.ss0 (the files capture_packs.py expects).
"""
from pathlib import Path
import os
import struct
import subprocess

ROOT = Path(os.environ.get('PIKMIN_BUILD_ROOT', Path(__file__).resolve().parent.parent)).resolve()
EREADER = '1123 - Card e-Reader+ (J).gba'
# Z80 PC of each game's idle level-menu loop ("Aボタンで問題カードをよみこみます").
MENU_Z80_PC = {'PikminPlucking': 0xE731, 'PikminParts': 0xBA6B, 'PikminPath': 0xCDB7}
DOWNLOAD_BUFFER = 0x27A1C  # EWRAM offset of the received program (u16 size + vpk0)


def main():
    for game, menu_pc in MENU_Z80_PC.items():
        dwn = ROOT / f'{game}.dwn'
        state = ROOT / f'{game}.ss0'
        data = dwn.read_bytes()
        commands = f'''run 400
run 5 8
run 120
run 5 80
run 30
run 5 1
run 120
run 5 1
run 120
joysend {dwn}
run 600
run 5 1
run 600
until 08053bb6 2000000
save {state}
quit
'''
        # Keys: 8=Start (title), 80=Down (つうしん), 1=A (menu, GameCube submenu, "save complete").
        result = subprocess.run([str(ROOT / 'build/harness'), str(ROOT / EREADER)], input=commands,
                                text=True, capture_output=True, check=True, timeout=120)
        if 'joysend ok' not in result.stdout:
            raise RuntimeError(f'{game}: e-Reader did not accept the upload\n{result.stdout}')
        s = state.read_bytes()
        ok = (struct.unpack_from('<I', s, 0x5C)[0] == 0x08053BB6
              and struct.unpack_from('<H', s, 0x1CE14)[0] == menu_pc
              and s[0x21000 + DOWNLOAD_BUFFER:][:len(data) - 0x34] == data[0x34:])
        if not ok:
            raise RuntimeError(f'{game}: generated state is not on the expected level menu')
        print(game, 'boot state created', flush=True)


if __name__ == '__main__':
    main()
