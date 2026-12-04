"""Where each door kind sits in each stage: the stage's block handlers (bank $20, blockkinds.py) applied to its level map
(the save RAM of a corpus dump of that stage). Kinds by what the handler writes to $C672 (and $C6CE = 1: treasure door).
Positions are block column, row (16 px each); a door is two blocks tall, so pairs show up.
  python3 tools/re/doorsites.py [STAGE_HEX ...]
"""
import collections, glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import dumpfile, WORK

rom = open(os.environ.get('WL2_ROM', WORK + '/wl2.gbc'), 'rb').read()
B = 0x20 * 0x4000
def rb(a): return rom[B + a - 0x4000]
def rw(a): return rb(a) | rb(a + 1) << 8
KIND = {0x4FBE: 'TREASURE', 0x4FDA: 'TREASURE2', 0x4F3A: 'EXIT', 0x4F60: 'SECRET'}

stages = [int(s, 16) for s in sys.argv[1:]] or list(range(0x33))
for s in stages:
    dumps = sorted(glob.glob(WORK + '/corpus/s%02X_*.bin' % s))
    lvl = None
    for p in dumps:
        d = dumpfile(p)
        if d['cpu'][0xC6F1] == 3 and d['cpu'][0xC6F2] & 15 == 1:
            lvl = d['sram']; break
    if lvl is None:
        print('stage %02X: no play dump' % s); continue
    disp = rw(0x5700 + s * 2)
    kind = {b: KIND.get(rw(disp + 2 + b * 2)) for b in range(128)}
    found = collections.defaultdict(list)
    for r in range(96):
        for c in range(160):
            v = lvl[(1 + r // 32) * 0x2000 + (r % 32) * 0x100 + c] & 0x7F
            k = kind.get(v)
            if k: found[k].append((c, r))
    print('stage %02X: ' % s + '  '.join('%s %d %s' % (k, len(v), ' '.join('%d,%d' % p for p in v[:8])) for k, v in sorted(found.items())))
