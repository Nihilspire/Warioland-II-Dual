"""Look at the level map in save RAM: dump a state, print SRAM banks as 256-byte rows (hex), and C400's block table."""
import sys, os
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, dumpfile, WORK

st = sys.argv[1] if len(sys.argv) > 1 else 'l11_walk'
D = f'{WORK}/smoke/{st}.bin'
run(['oc 1', f'load {WORK}/st/{st}.st', f'dump {D}'])
d = dumpfile(D)
s = d['sram']
print('sram', len(s))
for bank in range(4):
    print('== bank', bank)
    for r in range(32):
        row = s[bank * 0x2000 + r * 0x100: bank * 0x2000 + r * 0x100 + 0x100]
        if any(row):
            print('%X:%02X ' % (bank, 0xA0 + r), row.hex(' '))
cpu = d['cpu']
print('C400 table:')
for i in range(0, 0x400, 32):
    print('%04X' % (0xC400 + i), cpu[0xC400 + i:0xC400 + i + 32].hex(' '))
