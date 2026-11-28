"""Create the three standalone ROMs from an e-Reader ROM, a Pikmin 2 disc, and cards.

Example:
  python tools/compile_from_cards.py ./input /path/to/mgba/build ./output

The input folder holds the Japanese Card e-Reader+ ROM, the three card folders,
and either a Pikmin 2 (Japan) disc image (.iso, .gcm or .rvz) or, as before,
the three GameCube-transferred .ss0 states. With a disc, the GameCube upload is
emulated (extract_disc.py + make_boot_states.py), so no .ss0 is needed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

SOURCE = Path(__file__).resolve().parent.parent
GAMES = ('PikminPlucking', 'PikminParts', 'PikminPath')
EREADER = '1123 - Card e-Reader+ (J).gba'


DISC_SUFFIXES = ('.iso', '.gcm', '.rvz')


def find_disc(input_dir: Path) -> Path | None:
    discs = sorted(p for p in input_dir.iterdir() if p.is_file() and p.suffix.lower() in DISC_SUFFIXES)
    if len(discs) > 1:
        raise ValueError('More than one disc image in the input folder: ' + ', '.join(p.name for p in discs))
    return discs[0] if discs else None


def copy_inputs(input_dir: Path, work: Path) -> Path | None:
    """Copy inputs; return the disc image to extract from, or None when .ss0 states are supplied."""
    ereader = input_dir / EREADER
    if not ereader.is_file():      # any name, e.g. No-Intro's "(Japan)": find it by size and game code
        candidates = [p for p in input_dir.glob('*.gba') if p.stat().st_size == 0x800000
                      and p.read_bytes()[0xac:0xb0] == b'PSAJ']
        if len(candidates) != 1:
            raise ValueError('Missing the Card e-Reader+ (Japan) ROM (8 MiB .gba, game code PSAJ)')
        ereader = candidates[0]
    shutil.copy2(ereader, work / EREADER)
    states = [f'{game}.ss0' for game in GAMES]
    disc = find_disc(input_dir)
    if disc is None:
        missing = [name for name in states if not (input_dir / name).is_file()]
        if missing:
            raise ValueError('Missing a Pikmin 2 (Japan) disc image (.iso/.gcm/.rvz), '
                             'or the state file(s): ' + ', '.join(missing))
        for name in states:
            shutil.copy2(input_dir / name, work / name)
    for game in GAMES:
        cards = sorted((input_dir / game).glob('*.raw'))
        if len(cards) != 20:
            raise ValueError(f'{game} must contain exactly 20 .raw cards; found {len(cards)}')
        target = work / game
        target.mkdir()
        for card in cards:
            shutil.copy2(card, target / card.name)
    return disc


def run(script: str, work: Path, mgba_build: Path, *extra: str) -> None:
    env = os.environ | {'PIKMIN_BUILD_ROOT': str(work)}
    args = [sys.executable, str(SOURCE / 'tools' / script), *extra]
    if script == 'build_harness.py':
        args.append(str(mgba_build))
    subprocess.run(args, env=env, check=True)


def verify_and_copy(work: Path, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    destinations = [*(output / f'{game}.gba' for game in GAMES), output / 'README.txt', output / 'manifest.json']
    existing = [str(path) for path in destinations if path.exists()]
    if existing:
        raise FileExistsError('Refusing to overwrite: ' + ', '.join(existing))
    manifest = json.loads((work / 'native-roms' / 'manifest.json').read_text())
    for record in manifest.values():
        source = work / 'native-roms' / record['file']
        destination = output / record['file']
        if destination.exists():
            raise FileExistsError(f'Refusing to overwrite {destination}')
        if source.stat().st_size != 0x1000000:
            raise ValueError(f'{source.name} has an unexpected size')
        if hashlib.sha256(source.read_bytes()).hexdigest() != record['sha256']:
            raise ValueError(f'{source.name} checksum verification failed')
        shutil.copy2(source, destination)
    shutil.copy2(SOURCE / 'tools' / 'ROM_README.txt', output / 'README.txt')
    shutil.copy2(work / 'native-roms' / 'manifest.json', output / 'manifest.json')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input_dir', type=Path, help='folder containing the e-Reader ROM, a Pikmin 2 (Japan) disc image (or three .ss0 states), and three card folders')
    parser.add_argument('mgba_build', type=Path, help='directory containing a static mGBA build and build.ninja')
    parser.add_argument('output_dir', type=Path, help='new or existing directory for the three finished ROMs')
    args = parser.parse_args()
    input_dir = args.input_dir.resolve()
    mgba_build = args.mgba_build.resolve()
    output_dir = args.output_dir.resolve()
    if not (mgba_build / 'build.ninja').is_file() or not (mgba_build / 'libmgba.a').is_file():
        parser.error('mgba_build must contain build.ninja and libmgba.a')
    try:
        with tempfile.TemporaryDirectory(prefix='pikmin-ereader-build-') as temp:
            work = Path(temp)
            disc = copy_inputs(input_dir, work)
            run('build_harness.py', work, mgba_build)
            if disc is not None:
                run('extract_disc.py', work, mgba_build, str(disc), str(work))
                run('make_boot_states.py', work, mgba_build)
            run('capture_packs.py', work, mgba_build)
            run('build_native_roms.py', work, mgba_build)
            verify_and_copy(work, output_dir)
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        parser.exit(1, f'Build failed: {error}\n')
    print(f'Created ROMs in {output_dir}')


if __name__ == '__main__':
    main()
