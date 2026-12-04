# The adaptive app icon of Wario Land 2 Dual, in the playbook's format (the user's Pixel Icon Lab icons): a 54 x 54 pixel
# grid (2 dp a pixel), pixel art of something from the game over a five-step banded background, DUAL in 7-row pixel letters on
# rows 31-37 (white, a one-pixel dark drop), a monochrome layer for themed icons, everything that matters within 16.5 px of
# the middle (the 66 dp circle). Three designs, all drawn here from scratch (no game art), in the stage card's colours:
#   coin    a big gold coin with two small ones, on maroon rings
#   castle  the castle on its island, on sea rings
#   chest   a treasure chest spilling coins, on maroon rings
#   python3 make_icon.py DESIGN RES_DIR            mipmap-*/ic_launcher* into RES_DIR (adaptive, plus the old square and round)
#   python3 make_icon.py DESIGN --lab DIR          a Pixel Icon Lab export (project file to open and edit there, all sizes)
#   python3 make_icon.py DESIGN --png FILE SIZE    the visible square (72 dp) as one picture
#   python3 make_icon.py --sheet FILE              all designs side by side: layers, circle, squircle, monochrome
#   ICON_WORD=LINK python3 make_icon.py coin linkapp/res    Wario Land 2 Link's icon
import json, math, os, sys
from PIL import Image, ImageDraw

N = 54
WORD = os.environ.get('ICON_WORD', 'DUAL')    # ICON_WORD=LINK for Wario Land 2 Link (the same art, the other word)
INK, WHITE = '#1a0d12', '#ffffff'
#        outline-dark  dark       main       light      shine
GOLD = ('#5a2c10', '#b8701c', '#f0b028', '#f8d850', '#fff8c8')
RED = ('#3a0c18', '#561c2c', '#a04858', '#e89080', '#f8c8b8')
STONE = ('#3a1c24', '#a86870', '#e0a8a0', '#f0d0c0', '#fff0e8')
SAND = ('#4a2410', '#a86830', '#d8a058', '#f0c880', '#f8e8b8')
LEAF = ('#102818', '#1c5028', '#307838', '#58a840', '#a8d870')
WOOD = ('#2a1008', '#6a3018', '#985030', '#c07848', '#e0a070')
BANDS = {'maroon': ('#a04858', '#2e1d22'), 'sea': ('#8ad8d0', '#1e5a64')}
RINGS = (26.2, 19.6, 13.2, 7)
GLYPH = {
    'D': ['1111.', '1...1', '1...1', '1...1', '1...1', '1...1', '1111.'], 'U': ['1...1'] * 6 + ['.111.'],
    'A': ['.111.', '1...1', '1...1', '11111', '1...1', '1...1', '1...1'], 'L': ['1....'] * 6 + ['11111'],
    'I': ['111', '.1.', '.1.', '.1.', '.1.', '.1.', '111'], 'N': ['1...1', '11..1', '11..1', '1.1.1', '1..11', '1..11', '1...1'],
    'K': ['1...1', '1..1.', '1.1..', '11...', '1.1..', '1..1.', '1...1']}


def rgb(s): return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))
def hexa(c): return '#%02x%02x%02x' % tuple(c[:3])


def background(name):
    a, b = (rgb(c) for c in BANDS[name]); out = {}
    for y in range(N):
        for x in range(N):
            k = sum(math.hypot(x + .5 - N / 2, y + .5 - N / 2) < r for r in RINGS) / len(RINGS)
            out[x, y] = hexa([round(p + (q - p) * k) for p, q in zip(a, b)])
    return out


def poly(pts):
    """the pixels inside a polygon (centres)"""
    g = set()
    for y in range(N):
        for x in range(N):
            px, py, inside, j = x + .5, y + .5, False, len(pts) - 1
            for i in range(len(pts)):
                (xi, yi), (xj, yj) = pts[i], pts[j]
                if (yi > py) != (yj > py) and px < (xj - xi) * (py - yi) / (yj - yi) + xi: inside = not inside
                j = i
            if inside: g.add((x, y))
    return g


def disc(cx, cy, r, ry=None):
    ry = ry or r
    return {(x, y) for y in range(N) for x in range(N) if ((x + .5 - cx) / r) ** 2 + ((y + .5 - cy) / ry) ** 2 <= 1}


def box(x0, y0, x1, y1): return {(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)}


def paint(fg, px, col):
    for p in px: fg[p] = col


def ink(fg, shape):
    """a one-pixel dark line round a shape (where nothing of the art is already)"""
    for (x, y) in list(shape):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q not in shape and q not in fg: fg[q] = INK


def coin(fg, cx, cy, r, pal=GOLD):
    """a round coin, lit from the upper left: dark rim, raised inner ring, a shine"""
    _, dark, main, light, shine = pal
    body = disc(cx, cy, r)
    paint(fg, body, main)
    paint(fg, {p for p in body if (p[0] + .5 - cx) + (p[1] + .5 - cy) > r * .55}, dark)          # the shaded edge
    paint(fg, {p for p in body if (p[0] + .5 - cx) + (p[1] + .5 - cy) < -r * .85}, light)
    if r >= 5:
        inner = disc(cx, cy, r - 2.2)
        paint(fg, inner - disc(cx, cy, r - 3.2), dark)                                               # the raised ring
        paint(fg, {p for p in disc(cx, cy, r - 3.2) if (p[0] + .5 - cx) + (p[1] + .5 - cy) < 0}, light)
        paint(fg, {p for p in disc(cx, cy, r - 3.2) if (p[0] + .5 - cx) + (p[1] + .5 - cy) >= 0}, main)
        s = max(1, round(r * .22))                                                                   # a slot in the middle
        paint(fg, box(round(cx - .5), round(cy - r * .42), round(cx - .5) + 1, round(cy + r * .42) - 1), dark)
        paint(fg, box(round(cx - .5) - 1, round(cy - r * .42), round(cx - .5) - 1, round(cy + r * .42) - 1), shine)
    else:
        fg[int(cx - r * .4), int(cy - r * .4)] = shine
    ink(fg, body)
    return body


def sparkle(fg, x, y, big=False):
    for d in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)) + (((2, 0), (-2, 0), (0, 2), (0, -2)) if big else ()): fg[x + d[0], y + d[1]] = WHITE


def art_coin(fg):
    coin(fg, 27, 20, 9.6)
    sparkle(fg, 35, 13, True); sparkle(fg, 17, 26); sparkle(fg, 15, 15)


def art_castle(fg):
    # the island: a sand top, the woods on its left, a cliff, foam on row 28 (the letters start on 31)
    top = disc(27, 24.6, 14.5, 2.6)
    cliff = {(x, y + d) for (x, y) in top for d in (1, 2)} - top
    paint(fg, cliff, WOOD[1]); paint(fg, {p for p in cliff if p[1] >= 28}, WOOD[0]); paint(fg, {p for p in cliff if (p[0] + p[1]) % 5 == 0}, WOOD[2])
    paint(fg, top, SAND[2]); paint(fg, {p for p in top if p[1] <= 23}, SAND[3])
    woods = set()
    for cx, cy, r in ((15.5, 23, 2.8), (18.5, 21.5, 3), (14.5, 25.3, 2)):
        woods |= disc(cx, cy, r)
    paint(fg, woods, LEAF[2]); paint(fg, {p for p in woods if p[0] + p[1] < 37}, LEAF[3]); paint(fg, {p for p in woods if p[0] + p[1] > 41}, LEAF[1])
    # the castle: a wall, a keep with a hip roof, two towers with cones
    wall = box(22, 18, 32, 23); keep = box(24, 14, 30, 21); tl = box(20, 15, 22, 23); tr = box(32, 15, 34, 23)
    paint(fg, wall, STONE[2]); paint(fg, keep, STONE[3]); paint(fg, tl | tr, STONE[3])
    paint(fg, {p for p in tl | tr if p[0] in (22, 34)}, STONE[1]); paint(fg, {p for p in keep if p[0] == 30}, STONE[2])
    paint(fg, box(22, 23, 32, 23), STONE[1])
    for x in (23, 31): fg[x, 17] = STONE[2]                               # battlements either side of the keep
    paint(fg, box(26, 20, 28, 23), INK)                                   # the gate
    paint(fg, {(27, 16), (21, 18), (33, 18), (25, 17), (29, 17)}, INK)    # windows
    roof = poly([(23.5, 14.5), (27, 10.8), (30.5, 14.5)]) | box(24, 13, 30, 13)
    paint(fg, roof, RED[2]); paint(fg, {p for p in roof if p[0] <= 25}, RED[3]); paint(fg, {p for p in roof if p[0] >= 29}, RED[1])
    cones = poly([(19.6, 15), (21, 11.8), (22.4, 15)]) | poly([(31.6, 15), (33, 11.8), (34.4, 15)])
    paint(fg, cones, RED[2]); paint(fg, {p for p in cones if p[0] in (20, 32)}, RED[3])
    flag = {(28, 10), (29, 10)}; paint(fg, flag, GOLD[2]); fg[27, 10] = INK
    shape = top | cliff | woods | wall | keep | tl | tr | roof | cones | flag | {(27, 10)}
    for (x, y) in list(shape):
        for q in ((x + 1, y), (x - 1, y), (x, y - 1)):
            if q not in shape and q not in fg: fg[q] = INK
    paint(fg, {(x, 28) for x in range(13, 42) if (x, 27) in fg and (x, 28) not in fg and x % 3}, WHITE)   # foam


def art_chest(fg):
    body = box(17, 20, 37, 28)
    lid = box(17, 15, 37, 19) | box(18, 14, 36, 14) | box(20, 13, 34, 13)
    paint(fg, body, RED[2]); paint(fg, lid, RED[3])
    paint(fg, {p for p in lid if p[1] <= 14}, RED[4]); paint(fg, {p for p in body | lid if p[0] >= 36}, RED[1])
    for y in (23, 26): paint(fg, box(19, y, 35, y), RED[1])                     # planks
    paint(fg, {p for p in body | lid if p[0] in (17, 18, 36, 37) or p[1] == 28}, GOLD[2])                # gold bands
    paint(fg, {p for p in body | lid if p[0] == 17}, GOLD[3]); paint(fg, {p for p in body | lid if p[0] == 37}, GOLD[1])
    paint(fg, box(17, 19, 37, 19), GOLD[1]); paint(fg, box(17, 20, 37, 20), GOLD[3])                      # the lid's rim
    paint(fg, box(25, 19, 29, 23), GOLD[2]); paint(fg, box(25, 19, 29, 19), GOLD[3]); paint(fg, box(25, 23, 29, 23), GOLD[1])
    paint(fg, {(27, 21), (27, 22)}, INK)                                          # the keyhole
    ink(fg, body | lid)
    sparkle(fg, 34, 11); sparkle(fg, 14, 16)
    for cx, cy in ((13, 27), (41, 27)): coin(fg, cx, cy, 2.6)                    # coins spilled at its feet


DESIGNS = {'coin': (art_coin, 'maroon'), 'castle': (art_castle, 'sea'), 'chest': (art_chest, 'maroon')}


def letters(y0=31):
    w = sum(len(GLYPH[c][0]) for c in WORD) + len(WORD) - 1; x = math.ceil(N / 2 - w / 2); pts = set()
    for c in WORD:
        pts |= {(x + k, y0 + r) for r, row in enumerate(GLYPH[c]) for k, ch in enumerate(row) if ch == '1'}
        x += len(GLYPH[c][0]) + 1
    return pts


def foreground(design):
    fg = {}; DESIGNS[design][0](fg); pts = letters()
    for (x, y) in pts:
        if (x, y + 1) not in pts: fg[x, y + 1] = INK
    for p in pts: fg[p] = WHITE
    return fg, pts


def layer(px, size=N):
    im = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    for (x, y), c in px.items():
        if 0 <= x < N and 0 <= y < N: im.putpixel((x, y), rgb(c) + (255,))
    return im.resize((size, size), Image.NEAREST)


def mono(fg, pts, size):
    """white for the art's lit parts and the letters: the dark shades and the ink stay clear, so the shapes keep their lines"""
    halo = {(x + dx, y + dy) for (x, y) in pts for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    lum = lambda c: sum(k * v for k, v in zip((.3, .59, .11), rgb(c)))
    return layer({p: WHITE for p, c in fg.items() if p in pts or (lum(c) > 135 and p not in halo)}, size)


def full(design):
    im = layer(background(DESIGNS[design][1])); im.alpha_composite(layer(foreground(design)[0])); return im


def square(design, size, shape=None):
    """the visible 72 dp (the middle 36 pixels), as a launcher without adaptive icons shows it"""
    big = full(design).crop((9, 9, 45, 45)).resize((576, 576), Image.NEAREST)
    if shape:
        m = Image.new('L', (576, 576), 0); p = m.load(); r = 288 if shape == 'round' else 105
        for y in range(576):
            for x in range(576):
                if math.hypot(max(r - x - .5, x + .5 - (576 - r), 0), max(r - y - .5, y + .5 - (576 - r), 0)) <= r: p[x, y] = 255
        big.putalpha(m)
    return big.resize((size, size), Image.BOX if 576 % size == 0 else Image.LANCZOS)


XML = '''<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@mipmap/%(n)s_background"/>
    <foreground android:drawable="@mipmap/%(n)s_foreground"/>
    <monochrome android:drawable="@mipmap/%(n)s_monochrome"/>
</adaptive-icon>
'''


def resources(design, res, name='ic_launcher', rounds=True):
    fg, pts = foreground(design); bg = background(DESIGNS[design][1])
    for d, k in (('mdpi', 2), ('hdpi', 3), ('xhdpi', 4), ('xxhdpi', 6), ('xxxhdpi', 8)):
        out = os.path.join(res, 'mipmap-' + d); os.makedirs(out, exist_ok=True); s = N * k; old = 24 * k
        layer(bg, s).convert('RGB').save(os.path.join(out, name + '_background.png'), optimize=True)
        layer(fg, s).save(os.path.join(out, name + '_foreground.png'), optimize=True)
        mono(fg, pts, s).save(os.path.join(out, name + '_monochrome.png'), optimize=True)
        square(design, old, 'square').save(os.path.join(out, name + '.png'), optimize=True)
        if rounds: square(design, old, 'round').save(os.path.join(out, name + '_round.png'), optimize=True)
    out = os.path.join(res, 'mipmap-anydpi-v26'); os.makedirs(out, exist_ok=True)
    for f in [name] + ([name + '_round'] if rounds else []): open(os.path.join(out, f + '.xml'), 'w', newline='\n').write(XML % {'n': name})


def lab(design, out):
    name = 'wl2_dual'; os.makedirs(out, exist_ok=True); resources(design, os.path.join(out, 'res'), name, True)
    square(design, 512).convert('RGB').save(os.path.join(out, name + '-playstore.png'), optimize=True)

    def packed(px):
        pal = []; d = []
        for y in range(N):
            for x in range(N):
                c = px.get((x, y))
                if c and c not in pal: pal.append(c)
                d.append(pal.index(c) + 1 if c else 0)
        return {'pal': pal, 'd': d}
    a, b = BANDS[DESIGNS[design][1]]
    proj = {'app': 'pixel-icon-lab', 'v': 1, 'n': N, 'fg': packed(foreground(design)[0]), 'bg': packed(background(DESIGNS[design][1])),
            'primary': WHITE, 'secondary': a, 'palette': 'endesga', 'monoMode': 'light', 'custom': [],
            'recent': [WHITE, INK, a, b, GOLD[2], GOLD[3], RED[2], RED[3]],
            'mask': 'circle', 'grid': True, 'guides': True, 'name': name, 'label': 'Wario Land 2 Dual', 'dimOther': False}
    json.dump(proj, open(os.path.join(out, 'project.pixelicon.json'), 'w'), separators=(',', ':'))


def sheet(path):
    """per design: the whole 108 dp grid with the 66 dp circle drawn, the icon in a circle and a squircle, small, monochrome"""
    names = list(DESIGNS); S = 324; pad = 24; col = S * 2 + pad
    im = Image.new('RGB', (pad + len(names) * (col + pad), S * 2 + 3 * pad + 40), (40, 40, 46)); d = ImageDraw.Draw(im)
    for i, n in enumerate(names):
        x0 = pad + i * (col + pad); y0 = pad + 30
        d.text((x0, pad), '%d  %s' % (i + 1, n.upper()), fill=(255, 255, 255))
        g = full(n).resize((S, S), Image.NEAREST); im.paste(g, (x0, y0))
        c = S / 2; r = 16.5 * S / N; d.ellipse([x0 + c - r, y0 + c - r, x0 + c + r, y0 + c + r], outline=(255, 255, 255))
        im.paste(square(n, S, 'round'), (x0 + S + pad, y0), square(n, S, 'round'))
        im.paste(square(n, S, 'square'), (x0, y0 + S + pad), square(n, S, 'square'))
        for k, sz in enumerate((96, 48)):
            sq = square(n, sz, 'round'); im.paste(sq, (x0 + S + pad, y0 + S + pad + k * 104), sq)
        fg, pts = foreground(n); m = mono(fg, pts, N).crop((9, 9, 45, 45)).resize((192, 192), Image.NEAREST)
        dark = Image.new('RGBA', (192, 192), (30, 50, 60, 255)); dark.alpha_composite(m)
        mask = Image.new('L', (192, 192), 0); ImageDraw.Draw(mask).ellipse([0, 0, 191, 191], fill=255)
        im.paste(dark, (x0 + S + pad + 112, y0 + S + pad), mask)
    im.save(path)


if __name__ == '__main__':
    if sys.argv[1] == '--sheet': sheet(sys.argv[2])
    else:
        design = sys.argv[1].lower()
        if sys.argv[2] == '--lab': lab(design, sys.argv[3])
        elif sys.argv[2] == '--png': square(design, int(sys.argv[4])).save(sys.argv[3], optimize=True)
        else: resources(design, sys.argv[2])
    print('icon:', sys.argv[1:])
