"""Every room of every stage, with WIDE VIEW and the Link page checked in each.

  python3 tests/roomsweep.py [STAGE_HEX ...]          (default all, 00-32)

1. The playtest STAGE WARP (the game's stage select: $D510, then A; MainActivity.devAction) from the user's stage select
   (st/user_t6.st), A now and then to skip the scenes and the card, into play: sweep/sNN_start.st.
2. Every page of the stage's room table (00:2C98 + 2 * stage -> bank $0A; tools/re/rooms.py) that the ROM lists as a door
   destination: Wario put on that page and the game's own door step started ($C672 = $D1, $C6F2 = $12). The game then
   takes him through the door that page leads to, exactly as a real door does (tools/re/doorjump.py: the same landing
   as 2-1's real door, frame for frame). A page the table has no door for sends the game to the title, so only listed
   pages are used.
3. In each room reached: 300 frames with WIDE VIEW (256) and the self-check (right 120, left 120, still 60): frames in
   play, frames not wide while in play (a flash), the self-check's wrong pixels, side sprites without an OAM match; a
   wide picture and a real one; a dump.
4. tests/roomlink.py then loads each room's dump into the Link page.
Output in $WL2_WORK/sweep (game art: local only): rooms.txt, one line per page tried.
"""
import os, sys, glob
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools', 're'))
from drv import run, WORK
from rooms import rooms

OUT = WORK + '/sweep'
os.makedirs(OUT, exist_ok=True)
stages = [int(s, 16) for s in sys.argv[1:]] or list(range(0x33))


def val(out, key):
    for l in out.splitlines():
        if l.startswith(key + ':'): return [int(v, 16) for v in l.split(':', 1)[1].split()]
    return None


def pad(i):
    return 'R' if i < 120 else 'L' if i < 240 else ''


def stage(s):
    st0 = '%s/s%02X_start.st' % (OUT, s)
    lines = ['oc 1', 'load %s/st/user_t6.st' % WORK, 'poke D510 %02X' % s]
    for k in range(40):
        lines += ['run 3 A', 'run 27']
    lines += ['run 60', 'peek C6F1 2', 'peek C674 4', 'peek D53A 4', 'save ' + st0]
    o = run(lines)
    m = val(o, 'C6F1')
    res = []
    if not m or m[0] != 3 or m[1] & 15 != 1:
        return s, [('start', 'NOT IN PLAY %s' % m)]
    tries = [('start', None)]
    for box, idx in sorted(rooms(s).items(), key=lambda kv: kv[1][0]):
        if box[2] > 10 or box[3] > 6: continue               # junk records past the 10 x 6 page grid
        for i in idx:
            tries.append(('i%02d' % i, i))
    for name, i in tries:
        base = '%s/s%02X_%s' % (OUT, s, name)
        lines = ['oc 1', 'view 160', 'load ' + st0]
        if i is not None:
            y, x = (i // 10) * 256 + 0x90, (i % 10) * 256 + 0x80
            lines += ['poke D53A %02X' % (y >> 8), 'poke D53B %02X' % (y & 255), 'poke D53C %02X' % (x >> 8),
                      'poke D53D %02X' % (x & 255), 'poke C672 D1', 'poke C6F2 12', 'run 200']
        lines += ['run 2', 'peek C6F1 2', 'peek C674 4', 'peek D53A 4', 'peek D535 1', 'peek FFAD 4',     # a frame drawn
                  'save %s.st' % base, 'dump %s.bin' % base, 'shot %s_real.ppm' % base, 'view 256']
        for f in range(300):
            lines += ['run 1 ' + pad(f) if pad(f) else 'run 1', 'peek C6F1 2', 'wideinfo']
            if f == 20: lines += ['shot %s_wide.ppm' % base]
        o = run(lines)
        m, lim, pos, rm = val(o, 'C6F1'), val(o, 'C674'), val(o, 'D53A'), val(o, 'D535')
        play = wide = flash = chk = bad = spr = sbad = 0
        state = None
        for l in o.splitlines():
            if l.startswith('C6F1:'): state = [int(v, 16) for v in l.split()[1:3]]
            elif l.startswith('wide '):
                f = l.split()
                if state and state[0] == 3 and state[1] & 15 == 1:
                    play += 1
                    if int(f[1]) > 160: wide += 1
                    else: flash += 1
                if int(f[1]) > 160:
                    chk += int(f[6]); bad += int(f[7]); spr += int(f[9]); sbad += int(f[10])
        if not m or m[0] != 3 or m[1] & 15 != 1:
            res.append((name, 'NOT IN PLAY mode %s' % (m and '%02X %02X' % tuple(m[:2]))))
            continue
        box = '%d-%d x %d-%d' % (lim[2], lim[3], lim[1], lim[0])          # X pages, Y pages
        res.append((name, 'room %s  D535 %02X  wario %04X,%04X  play %d wide %d notwide %d  checked %d wrong %d  sprites %d unmatched %d'
                    % (box, rm[0], pos[0] << 8 | pos[1], pos[2] << 8 | pos[3], play, wide, flash, chk, bad, spr, sbad)))
    return s, res


with ThreadPoolExecutor(3) as ex, open(OUT + '/rooms.txt', 'w') as f:
    for s, res in ex.map(stage, stages):
        for name, r in res:
            line = 's%02X %-5s %s' % (s, name, r)
            print(line, flush=True); f.write(line + '\n')
