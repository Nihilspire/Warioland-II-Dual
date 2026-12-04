"""A dump's OAM: sprites on screen (x, y, tile, attributes), and the object slots ($C000 + 32 * i).
  python3 tools/re/oamlist.py DUMP
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import dumpfile, WORK

p = sys.argv[1]
d = dumpfile(p if p.startswith('/') else WORK + '/sweep/' + p)
c = d['cpu']
on = [(c[0xFE01 + i * 4] - 8, c[0xFE00 + i * 4] - 16, c[0xFE02 + i * 4], c[0xFE03 + i * 4]) for i in range(40)]
on = [s for s in on if -8 < s[0] < 168 and -16 < s[1] < 144]
print('sprites on screen:', len(on))
for s in on: print('  x %4d y %4d tile %02X attr %02X' % s)
for i in range(8):
    s = c[0xC000 + 32 * i:0xC000 + 32 * i + 32]
    if s[0] & 1: print('slot', i, 'flags %02X' % s[0], 'Y', s[3] | s[4] << 8, 'X', s[5] | s[6] << 8, 'screen', s[0xF] - 8, s[0xE] - 16)
