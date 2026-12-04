"""For a state: which lines of the last frame were drawn with BG colours other than the palette RAM's at the frame's end
(the Link page's snapshot), and which colours differ.
  python3 tools/re/linepals.py STATE [FRAMES]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import run, WORK

st = sys.argv[1]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 1
lines = ['load ' + (st if st.startswith('/') else WORK + '/sweep/' + st), 'run %d' % n] + ['linepal %d' % y for y in range(144)]
out = run(lines).splitlines()
cur = None; diff = {}
for l in out:
    if l.startswith('line '): cur = int(l.split()[1])
    elif l.strip().startswith('drawn:'): drawn = l.split()[1:]
    elif l.strip().startswith('now:'):
        now = l.split()[1:]
        d = [i for i in range(32) if drawn[i] != now[i]]
        if d: diff[cur] = (d, [drawn[i] for i in d], [now[i] for i in d])
print('lines whose colours differ from the frame end:', len(diff))
prev = None
for y in sorted(diff):
    if diff[y] != prev: print(' from line', y, 'colours', diff[y][0], 'drawn', diff[y][1], 'end', diff[y][2])
    prev = diff[y]
