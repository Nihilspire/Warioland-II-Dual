"""A stage warp from the user's stage select (the playtest STAGE WARP: $D510 then A), frame by frame: mode, screen, Wario
Y/X, the room ($C620, $D535) and the section's page limits. To find when the room is chosen from Wario's position.
  python3 tools/re/warpwatch.py STAGE_HEX [FRAMES]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import run, WORK

s = int(sys.argv[1], 16)
n = int(sys.argv[2]) if len(sys.argv) > 2 else 500
lines = ['load ' + WORK + '/st/user_t6.st', 'poke D510 %02X' % s, 'run 4 A']
for i in range(n):
    lines += ['run 1' + (' A' if i % 30 < 3 and i < int(os.environ.get('SKIP', '0')) else ''),'peek C6F1 2', 'peek D53A 4', 'peek C620 1', 'peek D535 1', 'peek C674 4']
out = [l for l in run(lines).splitlines() if ':' in l]
prev = None
for i in range(0, len(out), 5):
    row = ' '.join(l.split(':', 1)[1].strip() for l in out[i:i + 5])
    if row != prev: print(i // 5, row)
    prev = row
