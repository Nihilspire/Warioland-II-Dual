"""Block handlers a stage uses that few other stages use (bank $20 dispatchers), with how many of its map's blocks
(from a corpus dump) use each: the candidates for a stage's special block (2-4's skull block, say).
  python3 tools/re/oddhandlers.py STAGE_HEX [MAXSTAGES]
"""
import os, sys, glob, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import dumpfile, WORK
rom = open(os.environ.get('WL2_ROM', WORK + '/wl2.gbc'), 'rb').read()
def rw(a): o = 0x20 * 0x4000 + a - 0x4000; return rom[o] | rom[o + 1] << 8
def table(s): p = rw(0x5700 + 2 * s); return [rw(p + 2 + 2 * b) for b in range(128)]
S = int(sys.argv[1], 16); most = int(sys.argv[2]) if len(sys.argv) > 2 else 6
use = collections.Counter()
for s in range(0x33): use.update(set(table(s)))
lvl = None
for pth in sorted(glob.glob(WORK + '/corpus/s%02X_*.bin' % S)):
    d = dumpfile(pth)
    if d['cpu'][0xC6F1] == 3 and d['cpu'][0xC6F2] & 15 == 1: lvl = d['sram']; break
count = collections.Counter(); where = {}
for r in range(96):
    for c in range(160):
        b = lvl[(1 + r // 32) * 0x2000 + (r % 32) * 0x100 + c] & 0x7F
        count[b] += 1; where.setdefault(b, (c, r))
t = table(S)
for b, h in enumerate(t):
    if use[h] <= most and count[b]:
        print('block %02X handler 20:%04X (in %d stages) placed %d times, first at %s' % (b, h, use[h], count[b], where[b]))
