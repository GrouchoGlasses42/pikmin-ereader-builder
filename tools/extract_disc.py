"""Extract the three e-Reader download programs from a Pikmin 2 (Japan) disc.

Usage: python tools/extract_disc.py "Pikmin 2 (Japan).iso" OUTPUT_DIR

Accepts a plain .iso/.gcm or a Dolphin .rvz (RVZ needs `pip install zstandard`).
Writes PikminPlucking.dwn, PikminParts.dwn and PikminPath.dwn: exactly the
files the GameCube sends to the Card e-Reader+ through the link cable.
"""
from pathlib import Path
import hashlib
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gcdisc  # noqa: E402

DOWNLOADS = {
    'PikminPlucking': ('/user/Ebisawa/card_e_reader/pp1.dwn',
                       '26e6077c5234ac0a3e889be5b4e1dfd127d07810fde00db2da4a9091f4680ef9'),
    'PikminParts': ('/user/Ebisawa/card_e_reader/pp2.dwn',
                    'ef53024094879b2d4b86285f702373428f0c6d04fe1f24b7a07b28cf8aa36147'),
    'PikminPath': ('/user/Ebisawa/card_e_reader/pp3.dwn',
                   'a2d47418861d097da98367a294247349e8c1b999d2085b834a1644d72faeb942'),
}


def _crc_table():
    table = []
    for n in range(256):
        c = n
        for _ in range(8):
            c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
        table.append(c)
    return table


def download_crc_ok(data: bytes) -> bool:
    """e-Reader download header: LE CRC32 of bytes 4.. (seed 0xAA478422, no final XOR)."""
    table = _crc_table()
    crc = 0xAA478422
    for b in data[4:]:
        crc = (crc >> 8) ^ table[(crc ^ b) & 0xFF]
    return (len(data) > 0x34 and crc == struct.unpack_from('<I', data, 0)[0]
            and struct.unpack_from('<I', data, 0x2C)[0] == len(data) - 0x34)


def extract(disc_path: Path, out_dir: Path) -> None:
    disc = gcdisc.open_disc(disc_path)
    game_id = disc.read(0, 6).decode('ascii', 'replace')
    found = {path: (off, size) for path, off, size in gcdisc.files(disc)}
    out_dir.mkdir(parents=True, exist_ok=True)
    for game, (path, sha256) in DOWNLOADS.items():
        if path not in found:
            raise ValueError(f'{path} not found on disc {game_id}: a Pikmin 2 (Japan) disc is required')
        data = disc.read(*found[path])
        if not download_crc_ok(data):
            raise ValueError(f'{path}: bad e-Reader CRC (damaged or incomplete disc image)')
        if hashlib.sha256(data).hexdigest() != sha256:
            raise ValueError(f'{path}: unexpected content (different disc revision?)')
        (out_dir / f'{game}.dwn').write_bytes(data)
        print(f'{game}: {path} ({len(data)} bytes) from {game_id}')


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    extract(Path(sys.argv[1]), Path(sys.argv[2]))


if __name__ == '__main__':
    main()
