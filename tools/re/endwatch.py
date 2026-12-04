"""A stage's clear forced from play, frame by frame: mode, screen, $C6A7, $C723, the endings ($D521) and stages cleared
($D522-$D528). The progress bytes are zeroed first, so what the clear sets shows.
  python3 tools/re/endwatch.py STATE EXITKIND [FRAMES]      (EXITKIND 1 the exit, 2 secret exit / boss route)
How the clear is forced: Wario standing on the stage's exit block is what the game checks; here $C6A7 is set and the
game's end-of-stage mode entered ($C6F1 = $0A, $C6F2 = 0), as the exit handler leads to.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import run, WORK

st, kind = sys.argv[1], int(sys.argv[2])
n = int(sys.argv[3]) if len(sys.argv) > 3 else 900
lines = ['load ' + (st if st.startswith('/') else WORK + '/sweep/' + st)]
lines += ['poke %04X 00' % a for a in range(0xD521, 0xD529)]
lines += ['poke C6A7 %02X' % kind, 'poke C6F1 0A', 'poke C6F2 00']
for i in range(n):
    lines += ['run 1' + (' A' if i % 40 < 2 else ''), 'peek C6F1 2', 'peek C6A7 1', 'peek C723 1', 'peek D521 8', 'peek D510 1']
out = [l.split(':', 1)[1].strip() for l in run(lines).splitlines() if ':' in l and l[:4] in ('C6F1', 'C6A7', 'C723', 'D521', 'D510')]
prev = None
for i in range(0, len(out), 5):
    row = ' | '.join(out[i:i + 5])
    if row != prev: print(i // 5, row)
    prev = row
