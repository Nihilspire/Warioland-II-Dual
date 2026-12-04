"""Where a stage's objects are placed: the object layer beside the level map in save RAM (read by 0B:5781/587A). Row r's
bytes $B0-$FF (in bank 1 + r // 32, line r % 32 at +$100 per row) hold two cells each, high nibble the even column: bit 3 =
an object, bits 0-2 = its id in the room's list ($C100 + 2*id -> a bank-$3E record, tools/re/roomlists.py). The object
stands at block (row + 1, column).
  python3 tools/re/objmap.py DUMP [IDS]      (a dump of the stage in play, e.g. $WL2_WORK/sweep/s08_i21.bin)
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import dumpfile
d = dumpfile(sys.argv[1]); sram = d['sram']
ids = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else None
for r in range(96):
    base = (1 + r // 32) * 0x2000 + (r % 32) * 0x100
    for b in range(0x50):
        v = sram[base + 0xB0 + b]
        for col, nib in ((2 * b, v >> 4), (2 * b + 1, v & 15)):
            if nib & 8 and (ids is None or nib & 7 in ids):
                print('id %d  block row %3d col %3d   page x %d y %d   (y %04X x %04X)' % (nib & 7, r + 1, col, col // 16, (r + 1) // 16, (r + 1) * 16, col * 16))
