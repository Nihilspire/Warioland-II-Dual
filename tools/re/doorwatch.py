"""A door frame by frame from a corpus state with flashtest's input: mode, screen, Wario Y/X, $C620, $D535, page limits.
  python3 tools/re/doorwatch.py STATE [FRAMES] [POKEFRAME Y X]
With POKEFRAME: at that frame Wario's Y and X (hex, 16-bit) are poked, to see whether the room follows him.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import run, WORK


def pad(i):
    return 'RA' if i % 40 >= 30 else 'U' if i % 120 < 6 else 'D' if i % 240 < 4 else 'R'


st = sys.argv[1]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 200
pk = int(sys.argv[3]) if len(sys.argv) > 3 else -1
lines = ['load ' + (st if st.startswith('/') else WORK + '/corpus/' + st)]
for i in range(n):
    if i == pk:
        y, x = int(sys.argv[4], 16), int(sys.argv[5], 16)
        lines += ['poke D53A %02X' % (y >> 8), 'poke D53B %02X' % (y & 255), 'poke D53C %02X' % (x >> 8), 'poke D53D %02X' % (x & 255)]
    lines += ['run 1 ' + pad(i), 'peek C6F1 2', 'peek D53A 4', 'peek C620 1', 'peek D535 1', 'peek C674 4']
out = [l for l in run(lines).splitlines() if ':' in l]
prev = None
for i in range(0, len(out), 5):
    row = ' '.join(l.split(':', 1)[1].strip() for l in out[i:i + 5])
    if row.split()[:2] != (prev or '').split()[:2] or row.split()[6:] != (prev or '').split()[6:]: print(i // 5, row)
    prev = row
