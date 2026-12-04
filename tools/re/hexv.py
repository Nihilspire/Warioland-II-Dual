"""Hex view of a driver dump's CPU view: hexv.py DUMP START END  (dump name in the smoke folder, or a path)."""
import sys, os
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import WORK

p = sys.argv[1]
if not os.path.exists(p):
    p = f'{WORK}/smoke/{p}.bin'
d = open(p, 'rb').read()
a0, a1 = int(sys.argv[2], 16), int(sys.argv[3], 16)
base = 0
if len(sys.argv) > 4:          # region: wram (banks 0-7 as 0x0000-0x7FFF), vram, sram
    base = {'wram': 0x10000, 'vram': 0x18000, 'sram': 0x1C080}[sys.argv[4]]
for a in range(a0, a1, 32):
    print('%04X' % a, d[base + a:base + a + 32].hex(' '))
