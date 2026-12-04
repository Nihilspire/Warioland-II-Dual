"""WIDE VIEW through a transition, frame by frame: the game's mode and step, the picture's width and left edge, and how
much of each side is one colour, with a picture of every frame (work folder only: game art).

  python3 tools/re/transition.py STATE OUTDIR "L:150 U:4 -:240" [--view 256]

The program is a list of BUTTONS:FRAMES ('-' = nothing held), P:ADDR=VAL pokes (P:D510=01 then A:4 on the stage select
warps to stage 1) and FT:N (flashtest.py's input; tools/re/finddoors.py names states where it reaches a door). Prints
one line per frame where something changed and
writes OUTDIR/fNNNN.png for every frame, plus OUTDIR/sheet_*.png around each change of width.
"""
import argparse, os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import run, sheet

ap = argparse.ArgumentParser()
ap.add_argument('state'); ap.add_argument('out'); ap.add_argument('prog'); ap.add_argument('--view', type=int, default=256)
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
lines = ['view %d' % a.view, 'load %s' % a.state]
n = 0
for step in a.prog.split():
    if step.startswith('P:'):                      # P:D510=01 pokes before the next frame
        ad, v = step[2:].split('=')
        lines.append('poke %s %s' % (ad, v))
        continue
    b, k = step.split(':')
    if b == 'FT':                                  # FT:N: N frames of flashtest.py's input, from its frame 0
        for i in range(int(k)):
            p = 'RA' if i % 40 >= 30 else 'U' if i % 120 < 6 else 'D' if i % 240 < 4 else 'R'
            lines += ['run 1 %s' % p, 'peek C6F1 2', 'peek FF40 1', 'wideinfo', 'shot %s/f%04d.ppm' % (a.out, n)]
            n += 1
        continue
    for i in range(int(k)):
        lines += ['run 1 %s' % ('' if b == '-' else b), 'peek C6F1 2', 'peek FF40 1', 'wideinfo', 'shot %s/f%04d.ppm' % (a.out, n)]
        n += 1
out = run(lines).splitlines()
recs, cur = [], {}
for l in out:
    if l.startswith('C6F1:'):
        cur = {'mode': int(l.split()[1], 16), 'sub': int(l.split()[2], 16)}
    elif l.startswith('FF40:'):
        cur['lcdc'] = int(l.split()[1], 16)
    elif l.startswith('wide '):
        f = l.split()
        cur.update(w=int(f[1]), left=int(f[2]), top=int(f[3]))
        recs.append(cur)


def sides(path, w, left):
    """Share of the sides' pixels in their most common colour, and that colour (None when not wide)."""
    im = Image.open(path).convert('RGB')
    if im.width <= 160:
        return None, None
    px = [im.getpixel((x, y)) for y in range(0, im.height, 2) for x in list(range(0, left, 2)) + list(range(left + 160, im.width, 2))]
    if not px:
        return None, None
    from collections import Counter
    c, k = Counter(px).most_common(1)[0]
    return round(k / len(px), 2), c


prev = None
changes = []
for i, r in enumerate(recs):
    p = '%s/f%04d.ppm' % (a.out, i)
    im = Image.open(p); im.save(p[:-4] + '.png'); os.remove(p)
    flat, col = sides(p[:-4] + '.png', r['w'], r['left'])
    key = (r['mode'], r['sub'], r['w'], r['left'], r['lcdc'] & 0x80, flat == 1.0)
    if key != prev:
        print('f%04d mode %d sub %02X lcdc %02X w %d left %d sides-one-colour %s %s' % (i, r['mode'], r['sub'], r['lcdc'], r['w'], r['left'], flat, col or ''))
        if prev and prev[2] != r['w']:
            changes.append(i)
        prev = key
for c in changes:
    fr = [max(0, c - 4) + k for k in range(8) if max(0, c - 4) + k < len(recs)]
    sheet(['%s/f%04d.png' % (a.out, k) for k in fr], '%s/sheet_%04d.png' % (a.out, c), cols=4)
print('frames', len(recs), 'width changes at', changes)
