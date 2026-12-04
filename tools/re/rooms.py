"""Each stage's rooms (sections) from the ROM: 00:2C98 + stage*2 points (in bank $0A) to a table of 2-byte pointers, one
per 256 px page (index = X page + 10 * Y page, 00:1528 / 27:5E1D); each points to the page's room record: byte 0 ($FF: no
room), byte 1 Y start page << 4 | Y end page (exclusive), byte 2 X start page << 4 | X end page, byte 3 the camera mode
($C678). Prints each stage's distinct rooms and checks the exit / treasure door sites (tools/re/doorsites.py) against them.
  python3 tools/re/rooms.py
"""
import os, sys, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import dumpfile, WORK

rom = open(os.environ.get('WL2_ROM', WORK + '/wl2.gbc'), 'rb').read()
def r0(a): return rom[a]
def rA(a): return rom[0x0A * 0x4000 + a - 0x4000]


def rooms(s):
    p = r0(0x2C98 + s * 2) | r0(0x2C99 + s * 2) << 8
    out = {}
    for i in range(60):
        q = rA(p + i * 2) | rA(p + i * 2 + 1) << 8
        if not (0x4000 <= q < 0x8000): continue
        if rA(q) == 0xFF: continue
        y = rA(q + 1); x = rA(q + 2)
        box = (x >> 4, y >> 4, x & 15, y & 15)        # x0, y0, x1, y1 in pages
        if box[2] > box[0] and box[3] > box[1]:
            out.setdefault(box, []).append(i)
    return out


B20 = 0x20 * 0x4000
def rw20(a): return rom[B20 + a - 0x4000] | rom[B20 + a - 0x4000 + 1] << 8
KIND = {0x4FBE: 'T', 0x4FDA: 'T', 0x4F3A: 'E', 0x4F60: 'S'}

if __name__ == '__main__':
    for s in range(0x33):
        rs = rooms(s)
        dumps = sorted(glob.glob(WORK + '/corpus/s%02X_*.bin' % s))
        lvl = None
        for pth in dumps:
            d = dumpfile(pth)
            if d['cpu'][0xC6F1] == 3 and d['cpu'][0xC6F2] & 15 == 1: lvl = d['sram']; break
        sites = []
        if lvl:
            disp = rw20(0x5700 + s * 2)
            for r in range(96):
                for c in range(160):
                    v = lvl[(1 + r // 32) * 0x2000 + (r % 32) * 0x100 + c] & 0x7F
                    k = KIND.get(rw20(disp + 2 + v * 2))
                    if k and any(b[0] * 16 <= c < b[2] * 16 and b[1] * 16 <= r < b[3] * 16 for b in rs):
                        sites.append('%s %d,%d' % (k, c, r))
        print('stage %02X rooms %d: %s\n   in rooms: %s' % (s, len(rs), ' '.join('%d-%d x %d-%d' % (b[0], b[2], b[1], b[3]) for b in rs), ', '.join(sites)))
