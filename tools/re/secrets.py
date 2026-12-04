"""Every stage's treasure door, exit and secret exit, as the Link page's MAP finds them (link.js "Secrets"), from the ROM
and a corpus dump's level map:
  - the stage's block handlers (bank $20: pointer at 20:5700 + 2*stage to `ld a,(de); rst $28` + 128 handlers):
    20:4FBE / 20:4FDA treasure door ($C6CE = 1: mode 4, the treasure game), 20:4F3A exit ($C6A7 = 1),
    20:4F60 secret exit ($C6A7 = 2: 27:4AF7 then unlocks the stage from 27:4B1A's table instead of the next one);
  - only inside the stage's rooms (00:2C98 + 2*stage -> bank $0A table of 60 pointers -> room records; records that run
    past the 10 x 6 page grid are junk);
  - a door's lower block stands for it; per kind, the sites on a 47BC block when there are any (1-1's bedroom
    portraits use the treasure and exit blocks' numbers but hang on the wall; 47AB, "nothing at a door check", is
    floor in some stages). '?' after a site: kept without a 47BC block under it.
  python3 tools/re/secrets.py
"""
import os, sys, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import dumpfile, WORK
from rooms import rooms

rom = open(os.environ.get('WL2_ROM', WORK + '/wl2.gbc'), 'rb').read()
def rw(bank, a): o = bank * 0x4000 + a - 0x4000; return rom[o] | rom[o + 1] << 8
KIND = {0x4FBE: 'T', 0x4FDA: 'T', 0x4F3A: 'E', 0x4F60: 'S'}


def secret_stage(s):
    e = rw(0x27, 0x4B1A + 2 * s)
    o = 0x27 * 0x4000 + e - 0x4000
    return rom[o + 1] if rom[o] == 0x3E else None


for s in range(0x33):
    rs = rooms(s)
    rs = {b: pg for b, pg in rs.items() if b[2] <= 10 and b[3] <= 6}     # junk records run past the 10 x 6 page grid
    lvl = None
    for pth in sorted(glob.glob(WORK + '/corpus/s%02X_*.bin' % s)):
        d = dumpfile(pth)
        if d['cpu'][0xC6F1] == 3 and d['cpu'][0xC6F2] & 15 == 1: lvl = d['sram']; break
    if not lvl: print('stage %02X: no dump' % s); continue
    disp = rw(0x20, 0x5700 + s * 2)
    def blk(c, r): return lvl[(1 + r // 32) * 0x2000 + (r % 32) * 0x100 + c] & 0x7F
    def hnd(c, r): return rw(0x20, disp + 2 + blk(c, r) * 2)
    marks = []
    for r in range(95):
        for c in range(160):
            k = KIND.get(hnd(c, r))
            if not k or not any(b[0] * 16 <= c < b[2] * 16 and b[1] * 16 <= r < b[3] * 16 for b in rs): continue
            below = hnd(c, r + 1)
            if below in KIND: continue                        # the door's upper block: its lower one stands for it
            floor = below == 0x47BC
            if marks and marks[-1][0] == k and marks[-1][2] == r and marks[-1][1] + marks[-1][3] == c:
                marks[-1][3] += 1                             # the next block of the same door
                marks[-1][4] = marks[-1][4] or floor
            else:
                marks.append([k, c, r, 1, floor])
    # 47AB ("nothing at a door check") covers floors in some stages and wall pictures in others: per kind, the sites on a
    # 47BC block when there are any (1-1's portraits use the treasure door's block number but hang on the wall)
    keep = []
    for k in 'TES':
        mk = [m for m in marks if m[0] == k]
        on = [m for m in mk if m[4]]
        keep += on or mk
    marks = sorted(keep, key=lambda m: (m[2], m[1]))
    sec = secret_stage(s)
    print('stage %02X:' % s, ' '.join('%s %d,%d%s%s' % (k, c, r, '' if w == 1 else 'x%d' % w, '' if f else '?') for k, c, r, w, f in marks),
          '| secret route -> %02X' % sec if sec is not None else '')
