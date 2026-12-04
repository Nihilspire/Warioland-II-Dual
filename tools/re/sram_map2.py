"""Compact look at SRAM banks 1-3 of a dump made by sram_map.py: which rows/columns hold data."""
import sys
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import dumpfile, WORK

st = sys.argv[1] if len(sys.argv) > 1 else 'l11_walk'
d = dumpfile(f'{WORK}/smoke/{st}.bin')
s = d['sram']
c0 = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0
c1 = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x100
for bank in range(1, 4):
    rows = [s[bank * 0x2000 + r * 0x100: bank * 0x2000 + r * 0x100 + 0x100] for r in range(32)]
    used = [r for r in range(32) if any(x not in (0, 0xFF) for x in rows[r])]
    print('== bank', bank, 'rows used', ['%02X' % (0xA0 + r) for r in used])
    for r in range(32):
        row = rows[r]
        nz = [i for i, x in enumerate(row) if x not in (0, 0xFF)]
        if not nz:
            continue
        print('%X:%02X [%02X-%02X] ' % (bank, 0xA0 + r, nz[0], nz[-1]) + row[c0:c1].hex())
