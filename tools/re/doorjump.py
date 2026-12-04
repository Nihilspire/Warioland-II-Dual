"""Start the game's own door step anywhere: from a play state, Wario's Y/X poked, $C672 (door kind) and $C6F2 = $12 (the
door step), then frames until play; prints the steps, where Wario lands, the room and the page limits.
  python3 tools/re/doorjump.py STATE Y X [KIND] [FRAMES]      (Y X hex 16-bit, KIND hex, default D1)
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import run, WORK

st, y, x = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3], 16)
kind = int(sys.argv[4], 16) if len(sys.argv) > 4 else 0xD1
n = int(sys.argv[5]) if len(sys.argv) > 5 else 120
lines = ['load ' + (st if st.startswith('/') else WORK + '/corpus/' + st),
         'poke D53A %02X' % (y >> 8), 'poke D53B %02X' % (y & 255), 'poke D53C %02X' % (x >> 8), 'poke D53D %02X' % (x & 255),
         'poke C672 %02X' % kind, 'poke C6F2 12']
for i in range(n):
    lines += ['run 1', 'peek C6F1 2', 'peek D53A 4', 'peek C620 1', 'peek D535 1', 'peek C674 4']
out = [l for l in run(lines).splitlines() if ':' in l]
prev = None
for i in range(0, len(out), 5):
    row = ' '.join(l.split(':', 1)[1].strip() for l in out[i:i + 5])
    if row.split()[:2] != (prev or '').split()[:2] or row.split()[6:] != (prev or '').split()[6:]: print(i // 5, row)
    prev = row
print('end', row)
