"""VRAM writes during the picture, per line, over a few frames of a state (driver `vramlog`), and the tiles of the blocks
on screen that those writes touch.
  python3 tools/re/vramwatch.py STATE [FRAMES]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import run, WORK

st = sys.argv[1]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 3
lines = ['load ' + (st if st.startswith('/') else WORK + '/sweep/' + st), 'view 256']
for i in range(n):
    lines += ['run 1', 'echo frame %d' % i, 'vramlog']
print(run(lines))
