"""A stage's level with each door kind's blocks marked (game art: work folder only): treasure doors red, doors blue,
kind $41 green, $41 (4ECD) yellow, $61 magenta, $51 cyan, $01 white.
  python3 tools/re/doorpic.py STAGE_HEX OUT.png [ROWS] [HALF.png]
"""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import dumpfile, WORK
from levelpic import render
from PIL import ImageDraw

rom = open(os.environ.get('WL2_ROM', WORK + '/wl2.gbc'), 'rb').read()
B = 0x20 * 0x4000
def rb(a): return rom[B + a - 0x4000]
def rw(a): return rb(a) | rb(a + 1) << 8
COL = {0x4EA7: (0, 120, 255), 0x4EBA: (0, 120, 255), 0x4ECD: (255, 255, 0), 0x4EDB: (0, 255, 0), 0x4EF6: (255, 0, 255),
       0x4F1F: (255, 255, 255), 0x4F86: (0, 255, 255), 0x4FBE: (255, 0, 0), 0x4FDA: (255, 0, 0)}
s = int(sys.argv[1], 16); out = sys.argv[2]; rows = int(sys.argv[3]) if len(sys.argv) > 3 else 48
d = None
for p in sorted(glob.glob(WORK + '/corpus/s%02X_*.bin' % s)):
    dd = dumpfile(p)
    if dd['cpu'][0xC6F1] == 3 and dd['cpu'][0xC6F2] & 15 == 1: d = dd; break
im = render(d, rows)
dr = ImageDraw.Draw(im)
disp = rw(0x5700 + s * 2)
for r in range(rows):
    for c in range(160):
        v = d['sram'][(1 + r // 32) * 0x2000 + (r % 32) * 0x100 + c] & 0x7F
        h = rw(disp + 2 + v * 2)
        if h in COL:
            dr.rectangle([c * 16, r * 16, c * 16 + 15, r * 16 + 15], outline=COL[h], width=2)
im.save(out)
if len(sys.argv) > 4:                                   # a half-size copy (for a quick look)
    im.resize((im.width // 2, im.height // 2)).save(sys.argv[4])
print(out, im.size)
