"""Print a few of the card's bold-font tiles (signed tile numbers at $9000) as colour numbers 0-3."""
import sys
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import dumpfile, WORK

vram = dumpfile(WORK + '/smoke/card.bin')['vram']
for t in [0x20, 0x21, 0x2D, 0x30, 0x31, 0x3F, 0x44, 0x5B, 0x5C, 0x5D, 0x2E, 0x2F, 0x27, 0x3E]:
    off = 0x1000 + t * 16
    print('tile %02X' % t)
    for y in range(8):
        lo, hi = vram[off + y * 2], vram[off + y * 2 + 1]
        print('   ' + ''.join('.123'[((lo >> (7 - x)) & 1) | ((hi >> (7 - x)) & 1) << 1] for x in range(8)))
