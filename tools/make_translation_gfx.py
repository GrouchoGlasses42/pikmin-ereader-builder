"""Maintainer tool: render the English replacement graphics and record where
the Japanese ones appear. Writes tools/translation_gfx.py (plain data), so
normal builds need neither fonts nor this script.

Usage: python tools/make_translation_gfx.py REFERENCE_STATES_DIR

REFERENCE_STATES_DIR holds mGBA states in which each Japanese graphic is on
screen: menu-<game>.ss0 (title), <game>-clear.ss0, <game>-pause.ss0.
Only a checksum of each Japanese graphic is stored, never its pixels.
Requires Pillow and macOS's Arial Rounded Bold.
"""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT = '/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf'
OUT = Path(__file__).resolve().parent / 'translation_gfx.py'


sys.path.insert(0, str(Path(__file__).resolve().parent))
from translation import LAYOUTS  # noqa: E402

# game: [(image, VRAM offset, tiles wide, tiles high, layout, reference state)];
# 'blank' clears the region (the level menu's column frame).
GFX = {
    'PikminPlucking': [('Plucking', 0x10080, 16, 3, 'banner', 'menu-plk'),
                       ('clear', 0x10780, 9, 3, 'clear_obj', 'PikminPlucking-clear'),
                       ('pause', 0x047C0, 10, 3, 'linear10x3', 'PikminPlucking-pause'),
                       ('blank', 0x10680, 56, 1, None, 'menu-plk')],        # column frame
    'PikminParts': [('Marching', 0x10200, 16, 3, 'banner', 'menu-parts'),
                    ('clear', 0x104A0, 9, 3, 'clear_obj', 'PikminParts-clear'),
                    ('pause', 0x04840, 10, 3, 'linear10x3', 'PikminParts-pause'),
                    ('gameover', 0x040A0, 20, 3, 'linear20x3', 'PikminParts-gameover'),
                    ('blank', 0x10800, 56, 1, None, 'menu-parts')],
    'PikminPath': [('Connecting', 0x11660, 16, 3, 'banner', 'menu-path'),
                   ('clear', 0x000C0, 9, 3, 'linear9x3', 'PikminPath-clear'),
                   ('pause', 0x00BE0, 10, 3, 'linear10x3', 'PikminPath-pause'),
                   ('gameover', 0x00440, 20, 3, 'linear20x3', 'PikminPath-gameover'),
                   ('blank', 0x10180, 39, 1, None, 'menu-path')],
}


def to_tiles(img, order):
    out = bytearray()
    for tx, ty in order:
        for r in range(8):
            for c in range(0, 8, 2):
                out.append(img[ty * 8 + r][tx * 8 + c] | img[ty * 8 + r][tx * 8 + c + 1] << 4)
    return bytes(out)


def checksum(data):
    h = 0
    for i in range(0, len(data), 4):
        h = ((h << 5 | h >> 27) & 0xffffffff) ^ int.from_bytes(data[i:i + 4], 'little')
    return h


def mask(text, size, w, h, shear=0.0, dy=0):
    font = ImageFont.truetype(FONT, size)
    big = Image.new('L', (w * 4, h * 4), 0)
    d = ImageDraw.Draw(big)
    b = font.getbbox(text)
    d.text(((w * 4 - (b[2] - b[0])) // 2 - b[0], (h * 4 - (b[3] - b[1])) // 2 - b[1] + dy), text, font=font, fill=255)
    crop = big.crop((w * 3 // 2, h * 3 // 2, w * 3 // 2 + w, h * 3 // 2 + h))
    if shear:   # italic: shift each row right in proportion to its height above the middle
        slanted = Image.new('L', (w, h), 0)
        for y in range(h):
            row = crop.crop((0, y, w, y + 1))
            slanted.paste(row, (round((h / 2 - y) * shear), y))
        crop = slanted
    return crop


def title(word):
    """White anti-aliased lettering, grey levels 1-6 (OBJ palette 0)."""
    m = mask(word, 19, 128, 24, dy=1)
    return [[0 if v < 48 else min(6, 1 + v * 6 // 256) for v in (m.getpixel((x, y)) for x in range(128))] for y in range(24)]


def outlined(text, size, w, h, fill_rows, outline, edge=None, shear=0.0):
    """Solid letters (fill_rows picks the colour per row) with a 2 px outline."""
    m = mask(text, size, w, h, shear).point(lambda v: 255 if v >= 110 else 0)
    o1 = m.filter(ImageFilter.MaxFilter(3))
    o2 = o1.filter(ImageFilter.MaxFilter(3))
    img = [[0] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if m.getpixel((x, y)):
                img[y][x] = fill_rows(y)
            elif o2.getpixel((x, y)):
                img[y][x] = outline
            elif edge and o2.filter(ImageFilter.MaxFilter(3)).getpixel((x, y)):
                img[y][x] = edge
    return img


def main():
    states = Path(sys.argv[1])
    images = {name: title(name) for name in ('Plucking', 'Marching', 'Connecting')}
    # クリア: red (3) with an orange (5) highlight band, yellow (7) outline, slanted.
    images['clear'] = outlined('CLEAR', 17, 72, 24, lambda y: 5 if y in (7, 8) else 3, 7, shear=0.25)
    # ポーズ: green (14) shading to 13/12 at the top, white (11) outline, grey (9) edge.
    images['pause'] = outlined('PAUSE', 19, 80, 24, lambda y: 12 if y < 7 else 13 if y < 10 else 14, 11, edge=9)
    # ゲームオーバー: blue (1) with a light-blue (2) top, yellow (8) outline.
    images['gameover'] = outlined('GAME OVER', 19, 160, 24, lambda y: 2 if y < 9 else 1, 8)
    table = {}
    for game, items in GFX.items():
        rows = []
        for name, addr, w, h, layout, state in items:
            vram = (states / f'{state}.ss0').read_bytes()[0x1000:0x19000]
            jp = vram[addr:addr + w * h * 32]
            # probe: the busiest tile, so blank or unrelated VRAM rarely matches it
            probe = max(range(0, len(jp), 32), key=lambda o: sum(1 for b in jp[o:o + 32] if b))
            rows.append((name, addr, layout, len(jp), checksum(jp), probe, checksum(jp[probe:probe + 32])))
        table[game] = rows
    preview = Image.new('RGB', (160, 24 * len(images)), (40, 80, 160))
    for i, img in enumerate(images.values()):
        for y, row in enumerate(img):
            for x, v in enumerate(row):
                if v:
                    preview.putpixel((x, i * 24 + y), {1: (40, 60, 250), 2: (120, 170, 250), 8: (250, 230, 30), 3: (230, 30, 30), 5: (250, 160, 40), 7: (250, 230, 30), 9: (200, 200, 200),
                                                       11: (255, 255, 255), 12: (150, 250, 150), 13: (20, 230, 20), 14: (10, 180, 10)}
                                     .get(v, (40 * v, 40 * v, 40 * v)))
    preview.resize((640, 96 * len(images)), Image.NEAREST).save(states / 'english-graphics.png')
    lines = ['"""Generated by make_translation_gfx.py: English graphics (4-bit pixels,',
             'one hex string per row) and where the Japanese ones appear in VRAM',
             '(only their checksums are stored)."""', '']
    lines.append('IMAGES = {')
    for name, img in images.items():
        lines.append(f'    {name!r}: [')
        lines += [f"        '{''.join('%x' % v for v in row)}'," for row in img]
        lines.append('    ],')
    lines.append('}')
    lines.append('# game: [(image, VRAM offset, tile layout, bytes, checksum of the Japanese tiles,')
    lines.append('#        probe tile offset, probe tile checksum)]')
    lines.append('GFX = {')
    for game, rows in table.items():
        lines.append(f'    {game!r}: [')
        lines += [f'        ({n!r}, {a:#07x}, {l!r}, {ln}, {c:#010x}, {p:#05x}, {pc:#010x}),' for n, a, l, ln, c, p, pc in rows]
        lines.append('    ],')
    lines.append('}')
    OUT.write_text('\n'.join(lines) + '\n')
    print('wrote', OUT)


if __name__ == '__main__':
    main()
