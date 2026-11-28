"""English translation of the three Pikmin e-Reader games.

Text: the JP Card e-Reader+ prints only double-byte Shift-JIS through a 10x11
font in the firmware ROM. Latin text uses dual-letter glyphs: rarely used
level-2 kanji (lead bytes 0x9C-0x9D) are redrawn so each shows two narrow
letters ("Pi", "ck", " a"...). Two bytes then display two letters, so English
fits in the space of the Japanese strings and nothing in the programs moves.

Graphics (title banners, クリア, ポーズ): the English tiles and the checksums
of the Japanese ones are data in translation_gfx.py (made by
make_translation_gfx.py). `gfx_table(game)` lays them out for the loader,
which swaps a Japanese graphic for the English one when it appears in VRAM.

`rom_patches()` returns (ROM offset, bytes) for the font; `state_patches(game)`
returns (Z80 address, original bytes, new bytes) for each capture.
"""

# The firmware has two Shift-JIS fonts, indexed by code. Each record is the
# code itself (16-bit BE) followed by 16-bit rows, MSB = leftmost pixel.
# (record of 0x8140, bitmap rows, cell width, top row of capitals)
FONTS = [(0x5154C0, 10, 10, 1),   # small font: menus, prompts, Connecting hints
         (0x4E6C18, 12, 12, 2)]   # large font: Plucking/Marching in-game text
FIRST_CODE = 0x9C40       # dual-letter glyphs are assigned from here (level-2 kanji)
FULL_SPACE = 0x8140

# 4x7 letters (cap height 7, rows 1-7 of the glyph) with descenders on rows 8-9.
# Each letter sits in a fixed slot (5 px small font, 6 px large): a 4 px box
# plus spacing; M, W, m, w, V, Y, v use the spacing column too. i and l have
# serifs so they fill their slot like the other letters (no holes in words).
# Rows are listed from the cap line; a glyph with 9 rows uses the descender.
F = {
 'A': ['.##.', '#..#', '#..#', '####', '#..#', '#..#', '#..#'],
 'B': ['###.', '#..#', '#..#', '###.', '#..#', '#..#', '###.'],
 'C': ['.##.', '#..#', '#...', '#...', '#...', '#..#', '.##.'],
 'D': ['###.', '#..#', '#..#', '#..#', '#..#', '#..#', '###.'],
 'E': ['####', '#...', '#...', '###.', '#...', '#...', '####'],
 'F': ['####', '#...', '#...', '###.', '#...', '#...', '#...'],
 'G': ['.##.', '#..#', '#...', '#.##', '#..#', '#..#', '.###'],
 'H': ['#..#', '#..#', '#..#', '####', '#..#', '#..#', '#..#'],
 'I': ['###', '.#.', '.#.', '.#.', '.#.', '.#.', '###'],
 'J': ['..##', '...#', '...#', '...#', '#..#', '#..#', '.##.'],
 'K': ['#..#', '#..#', '#.#.', '##..', '#.#.', '#..#', '#..#'],
 'L': ['#...', '#...', '#...', '#...', '#...', '#...', '####'],
 'M': ['#...#', '##.##', '#.#.#', '#.#.#', '#...#', '#...#', '#...#'],
 'N': ['#..#', '##.#', '##.#', '#.##', '#.##', '#..#', '#..#'],
 'O': ['.##.', '#..#', '#..#', '#..#', '#..#', '#..#', '.##.'],
 'P': ['###.', '#..#', '#..#', '###.', '#...', '#...', '#...'],
 'Q': ['.##.', '#..#', '#..#', '#..#', '#..#', '#.#.', '.#.#'],
 'R': ['###.', '#..#', '#..#', '###.', '#.#.', '#..#', '#..#'],
 'S': ['.##.', '#..#', '#...', '.##.', '...#', '#..#', '.##.'],
 'T': ['###', '.#.', '.#.', '.#.', '.#.', '.#.', '.#.'],
 'U': ['#..#', '#..#', '#..#', '#..#', '#..#', '#..#', '.##.'],
 'V': ['#...#', '#...#', '#...#', '.#.#.', '.#.#.', '..#..', '..#..'],
 'W': ['#...#', '#...#', '#...#', '#.#.#', '#.#.#', '##.##', '#...#'],
 'X': ['#..#', '#..#', '.##.', '.##.', '.##.', '#..#', '#..#'],
 'Y': ['#...#', '#...#', '.#.#.', '..#..', '..#..', '..#..', '..#..'],
 'Z': ['####', '...#', '..#.', '.##.', '.#..', '#...', '####'],
 'a': ['', '', '.##.', '...#', '.###', '#..#', '.###'],
 'b': ['#...', '#...', '###.', '#..#', '#..#', '#..#', '###.'],
 'c': ['', '', '.###', '#...', '#...', '#...', '.###'],
 'd': ['...#', '...#', '.###', '#..#', '#..#', '#..#', '.###'],
 'e': ['', '', '.##.', '#..#', '####', '#...', '.###'],
 'f': ['..##', '.#..', '###.', '.#..', '.#..', '.#..', '.#..'],
 'g': ['', '', '.###', '#..#', '#..#', '#..#', '.###', '...#', '.##.'],
 'h': ['#...', '#...', '###.', '#..#', '#..#', '#..#', '#..#'],
 'i': ['.#.', '', '##.', '.#.', '.#.', '.#.', '###'],
 'j': ['..#', '', '.##', '..#', '..#', '..#', '..#', '#.#', '.#.'],
 'k': ['#...', '#...', '#..#', '#.#.', '##..', '#.#.', '#..#'],
 'l': ['##.', '.#.', '.#.', '.#.', '.#.', '.#.', '###'],
 'm': ['', '', '####.', '#.#.#', '#.#.#', '#.#.#', '#.#.#'],
 'n': ['', '', '###.', '#..#', '#..#', '#..#', '#..#'],
 'o': ['', '', '.##.', '#..#', '#..#', '#..#', '.##.'],
 'p': ['', '', '###.', '#..#', '#..#', '#..#', '###.', '#...', '#...'],
 'q': ['', '', '.###', '#..#', '#..#', '#..#', '.###', '...#', '...#'],
 'r': ['', '', '#.##', '##..', '#...', '#...', '#...'],
 's': ['', '', '.###', '#...', '.##.', '...#', '###.'],
 't': ['.#..', '.#..', '###.', '.#..', '.#..', '.#..', '..##'],
 'u': ['', '', '#..#', '#..#', '#..#', '#..#', '.###'],
 'v': ['', '', '#...#', '#...#', '.#.#.', '.#.#.', '..#..'],
 'w': ['', '', '#...#', '#...#', '#.#.#', '#.#.#', '.#.#.'],
 'x': ['', '', '#..#', '.##.', '.##.', '.##.', '#..#'],
 'y': ['', '', '#..#', '#..#', '#..#', '#..#', '.###', '...#', '.##.'],
 'z': ['', '', '####', '..#.', '.#..', '#...', '####'],
 '0': ['.##.', '#..#', '#.##', '##.#', '#..#', '#..#', '.##.'],
 '1': ['.#.', '##.', '.#.', '.#.', '.#.', '.#.', '###'],
 '2': ['.##.', '#..#', '...#', '..#.', '.#..', '#...', '####'],
 '3': ['###.', '...#', '...#', '.##.', '...#', '...#', '###.'],
 '4': ['..#.', '.##.', '#.#.', '#.#.', '####', '..#.', '..#.'],
 '5': ['####', '#...', '###.', '...#', '...#', '#..#', '.##.'],
 '6': ['.##.', '#...', '#...', '###.', '#..#', '#..#', '.##.'],
 '7': ['####', '...#', '..#.', '..#.', '.#..', '.#..', '.#..'],
 '8': ['.##.', '#..#', '#..#', '.##.', '#..#', '#..#', '.##.'],
 '9': ['.##.', '#..#', '#..#', '.###', '...#', '...#', '.##.'],
 ' ': [],
 '!': ['#', '#', '#', '#', '#', '', '#'],
 '?': ['.##.', '#..#', '...#', '..#.', '.#..', '', '.#..'],
 '.': ['', '', '', '', '', '', '#'],
 ',': ['', '', '', '', '', '', '.#', '#.'],
 ':': ['', '', '#', '', '', '#', ''],
 "'": ['#', '#', ''],
 '-': ['', '', '', '###', '', '', ''],
 '=': ['', '', '###', '', '###', '', ''],
}

# (Z80 address, original Japanese, English). Full-width characters in the
# English are kept as-is: ０２ digits the game overwrites, and 　 placeholder
# cells an icon is drawn over, stay at the same byte offsets as in Japanese.
COMMON = [
    ('Ａボタンで問題カードをよみこみます', 'Press A to scan a puzzle card'),
    ('問題カードをとおしてください', 'Swipe a puzzle card'),
    ('問題をえらんでください', 'Choose a puzzle'),
    ('よみこみしっぱい！', 'Scan failed!'),
    ('問題をクリアしました', 'Puzzle cleared!'),
    ('Ａボタンでゲームをはじめます', 'Press A to start'),
]
STRINGS = {
    'PikminPlucking': [
        (0x9c16, 'ゲームにもどる', 'Back to game'),
        (0x9c25, 'はじめからやりなおす', 'Restart puzzle'),
        (0x9c3a, 'おわる', 'Quit'),
        (0x9f32, 'もうぬけません', 'No more plucks'),
        (0xa022, 'すべてのピクミンをぬくのだ！', 'Pluck all the Pikmin!'),
        (0xb036, 'ひっこぬきピクミン', 'Plucking'),
        *zip((0xdffc, 0xe01f, 0xe03c, 0xe053, 0xe093, 0xe0a8), *zip(*COMMON)),
        (0xe066, 'ひっこぬきピクミンの問題カードではありません', "This isn't a Plucking puzzle card"),
    ],
    'PikminParts': [
        (0x4c7e, 'てくてくピクミン', 'Marching'),
        (0x7af4, 'アヒルちゃん', 'Rubber Ugly'),
        (0x8482, 'あと００匹死ぬと終わり', 'Lose００ more and fail'),
        (0x86a2, 'ピクミンを　　まで移動せよ！', 'Pikmin to 　　!'),
        (0x86bf, '００匹死んだら終わり', '００ lost: game over'),
        (0x89e7, 'ゲームにもどる', 'Back to game'),
        (0x89f6, 'マップをみる', 'View map'),
        (0x8a03, 'はじめからやりなおす', 'Restart puzzle'),
        (0x8a18, 'おわる', 'Quit'),
        (0x8d22, 'まだピクミンがいます。つづけますか？', 'Pikmin are left. Keep going?'),
        (0x8d47, 'つづける', 'Continue'),
        (0x8d50, 'おわる', 'Quit'),
        (0x8e0c, 'はじめからやりなおす', 'Restart puzzle'),
        (0x8e21, 'おわる', 'Quit'),
        (0x96a0, 'ピクミンを見失うので動かせない', "Can't move: you'd lose Pikmin"),
        *zip((0xb336, 0xb359, 0xb376, 0xb38d, 0xb3cd, 0xb3e2), *zip(*COMMON)),
        (0xb3a0, '　てくてくピクミンの問題カードではありません', "This isn't a Marching puzzle card"),
    ],
    'PikminPath': [
        (0x6bf4, 'つなげてピクミン', 'Connecting'),
        (0x81d9, '入れ替えるパネルを選択してください', 'Choose a panel to swap'),
        (0x81fc, 'ピクミンがいるので、えらべません', "Can't select: Pikmin there"),
        (0x821d, '敵がいるので、えらべません', "Can't select: enemy there"),
        (0x8238, '障害物があるので、えらべません', "Can't select: obstacle"),
        (0x8257, 'ポッドがあるので、えらべません', "Can't select: pod there"),
        (0x8276, 'もうえらべません', 'No more swaps'),
        (0x8287, '選択済みです', 'Selected'),
        (0x8294, 'ここはえらべません', "Can't pick here"),
        (0x82a7, 'ポッドまで道をつなげて', 'Link a path to the pod'),
        (0x82be, '手詰まりです', 'Dead end!'),
        (0x82cb, 'エディットモード', 'Edit mode'),
        (0xbd40, 'ゲームにもどる\nはじめからやりなおす\nおわる', 'Back to game\nRestart puzzle\nQuit'),
        (0xbe69, 'はじめからやりなおす\nおわる', 'Restart puzzle\nQuit'),
        *zip((0xc581, 0xc5a4, 0xc5c1, 0xc5d8, 0xc633, 0xc5eb), *zip(*COMMON)),
        (0xc608, 'つなげてピクミンの問題カードではありません', "This isn't a Connecting puzzle card"),
    ],
}


# Messages the games centre by choosing their start position for the Japanese
# length. They are padded with leading spaces (half a cell each) so the English
# sits in the middle of the original span. Menu lists, counters and strings
# with an icon placeholder keep their layout.
CENTERED = {
    'PikminPlucking': {0x9f32, 0xa022, 0xdffc, 0xe01f, 0xe03c, 0xe053, 0xe066, 0xe093, 0xe0a8},
    'PikminParts': {0x8d22, 0x96a0, 0xb336, 0xb359, 0xb376, 0xb38d, 0xb3a0, 0xb3cd, 0xb3e2},
    'PikminPath': {0x81d9, 0x81fc, 0x821d, 0x8238, 0x8257, 0x8276, 0x8287, 0x8294, 0x82a7, 0x82be,
                   0xc581, 0xc5a4, 0xc5c1, 0xc5d8, 0xc5eb, 0xc608, 0xc633},
}


def _centered(game, address, japanese, english):
    if address not in CENTERED[game]:
        return english
    cells = len(japanese)                       # all-double-byte: one cell per character
    return ' ' * max(0, (2 * cells - len(english)) // 2) + english


def _tokens(text):
    """Split into ('pair', 'ab') units and ('raw', bytes) units."""
    out, run = [], ''
    def flush():
        nonlocal run
        if run:
            if len(run) % 2:
                run += ' '
            out.extend(('pair', run[i:i + 2]) for i in range(0, len(run), 2))
            run = ''
    for ch in text:
        if ch == '\n':
            flush(); out.append(('raw', b'\n'))
        elif ord(ch) < 0x80:
            run += ch
        else:
            flush(); out.append(('raw', ch.encode('shift_jis')))
    flush()
    return out


def _codes():
    pairs = sorted({p for game, strings in STRINGS.items() for address, jp, en in strings
                    for kind, p in _tokens(_centered(game, address, jp, en)) if kind == 'pair' and p != '  '})
    table, code = {}, FIRST_CODE
    for p in pairs:
        table[p] = code
        code += 1
        if code & 0xff == 0x7f:
            code += 1
        if code & 0xff == 0xfd:
            code = (code & 0xff00) + 0x140
    table['  '] = FULL_SPACE
    assert code < 0x9f00, 'too many letter pairs'
    return table


def _font_index(code):
    lead, trail = code >> 8, code & 0xff
    return (lead - 0x81 - (3 if lead >= 0x88 else 0)) * 188 + trail - 0x40 - (1 if trail > 0x7f else 0)


def _glyph(pair, font=FONTS[0]):
    _, height, cell, top = font
    slot_width = cell // 2
    rows = [0] * height
    for slot, ch in enumerate(pair):
        if ch not in F:
            raise ValueError(f'no glyph for {ch!r}')
        art = F[ch]
        width = max((len(r) for r in art), default=0)
        x0 = slot * slot_width + max(0, (slot_width - 1 - width) // 2)
        for y, line in enumerate(art):
            for x, c in enumerate(line):
                if c == '#':
                    rows[top + y] |= 1 << (15 - (x0 + x))
    return b''.join(r.to_bytes(2, 'big') for r in rows)


def encode(text, table=None):
    table = table or _codes()
    out = bytearray()
    for kind, value in _tokens(text):
        out += table[value].to_bytes(2, 'big') if kind == 'pair' else value
    return bytes(out)


def rom_patches():
    """Glyph bitmaps for every letter pair in both fonts, as (ROM offset, bytes).
    Only the rows are written; each record's code header stays intact."""
    table = _codes()
    return [(base + _font_index(code) * (2 + 2 * height) + 2, _glyph(pair, font))
            for font in FONTS for base, height, _, _ in [font]
            for pair, code in sorted(table.items(), key=lambda kv: kv[1]) if code != FULL_SPACE]


def state_patches(game):
    """(Z80 address, original bytes, replacement) for one game's strings."""
    table = _codes()
    patches = []
    for address, japanese, english in STRINGS[game]:
        original = japanese.encode('shift_jis')
        new = encode(_centered(game, address, japanese, english), table)
        if len(new) > len(original):
            raise ValueError(f'{game} {address:#x}: {english!r} is {len(new)} bytes, room for {len(original)}')
        for keep in ('０', '　'):             # digits the game writes, icon cells
            if keep in english:
                k = keep.encode('shift_jis')
                at = [i for i in range(0, len(original), 2) if original[i:i + 2] == k]
                if any(new[i:i + 2] != k for i in at):
                    raise ValueError(f'{game} {address:#x}: {keep!r} cells must stay at byte offsets {at}')
        patches.append((address, original + b'\0', new + bytes(len(original) + 1 - len(new))))
    return patches


GFX_TABLE = 0x2000   # loader offset (ROM 0x802000) of the graphics table


def _sprites(parts):
    order = []
    for x0, y0, w, h in parts:
        order += [(x0 + t % w, y0 + t // w) for t in range(w * h)]
    return order


# Tile order in VRAM as (tile x, tile y) of the picture, per layout.
LAYOUTS = {
    'banner': _sprites([(0, 0, 4, 2), (4, 0, 4, 2), (8, 0, 4, 2), (12, 0, 4, 2),
                        (0, 2, 4, 1), (4, 2, 4, 1), (8, 2, 4, 1), (12, 2, 4, 1)]),
    'clear_obj': _sprites([(0, 0, 4, 2), (4, 0, 4, 2), (8, 0, 1, 2), (0, 2, 4, 1), (4, 2, 4, 1), (8, 2, 1, 1)]),
    'linear9x3': [(t % 9, t // 9) for t in range(27)],
    'linear10x3': [(t % 10, t // 10) for t in range(30)],
    'linear20x3': [(t % 20, t // 20) for t in range(60)],
}


def _tiles(rows, order):
    img = [[int(c, 16) for c in row] for row in rows]
    out = bytearray()
    for tx, ty in order:
        for r in range(8):
            for c in range(0, 8, 2):
                out.append(img[ty * 8 + r][tx * 8 + c] | img[ty * 8 + r][tx * 8 + c + 1] << 4)
    return bytes(out)


def gfx_table(game, base=0x08800000 + GFX_TABLE):
    """Graphics table + English tiles for the loader, to place at `base`."""
    from translation_gfx import IMAGES, GFX
    entries = GFX[game]
    data_at = base + 24 * (len(entries) + 1)
    table, data = bytearray(), bytearray()
    for image, vram, layout, length, checksum, probe, probe_sum in entries:
        if image == 'blank':      # e.g. the column frame: cleared, no tiles stored
            pointer, tiles = 0, b''
        else:
            pointer, tiles = data_at + len(data), _tiles(IMAGES[image], LAYOUTS[layout])
            assert len(tiles) == length
        for value in (0x06000000 + vram, length, checksum, pointer, probe, probe_sum):
            table += value.to_bytes(4, 'little')
        data += tiles
    return bytes(table + bytes(24) + data)


def preview(path):
    """Render every translated string with the generated glyphs (for review)."""
    from PIL import Image
    table = _codes()
    glyphs = {code: _glyph(p) for p, code in table.items() if code != FULL_SPACE}
    lines = [line for strings in STRINGS.values() for _, _, en in strings for line in en.split('\n')]
    im = Image.new('RGB', (250, 13 * len(lines) + 4), (0, 0, 0))
    for li, text in enumerate(lines):
        x = 4
        for kind, value in _tokens(text):
            if kind == 'pair':
                data = glyphs.get(table[value])
                if data:
                    for r in range(10):
                        v = int.from_bytes(data[2 * r:2 * r + 2], 'big')
                        for c in range(10):
                            if v >> (15 - c) & 1:
                                im.putpixel((x + c, 2 + li * 13 + r), (255, 255, 255))
            x += 10
    im.save(path)


if __name__ == '__main__':
    import sys
    table = _codes()
    print(len(table) - 1, 'letter pairs, codes', hex(FIRST_CODE), '-', hex(max(c for c in table.values())))
    for game in STRINGS:
        print(game, len(state_patches(game)), 'strings')
    if len(sys.argv) > 1:
        preview(sys.argv[1])
