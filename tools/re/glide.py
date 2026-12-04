"""Glide Wario through every room of a stage a few pixels a frame (poking his position each frame, in rows), so the camera
scrolls as in play and objects wake at its edge as they do in play; every object seen is listed by type (slot +7) with
where it was and its routine (+$1E/$1F). Starts from the room sweep's states.
  python3 tools/re/glide.py STAGES_HEX,... [TYPE_HEX|-] [ROWSTEP_HEX] [SPEED]
"""
import os, sys, re, subprocess, collections
from concurrent.futures import ThreadPoolExecutor
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
DRIVE = os.path.expanduser('~/.cache/wl2-dual-build/out/host/drive')
stages = [s.upper() for s in sys.argv[1].split(',')]
WANT = int(sys.argv[2], 16) if len(sys.argv) > 2 and sys.argv[2] not in ('', '-') else None
ROW = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x40
SPEED = int(sys.argv[4]) if len(sys.argv) > 4 else 3
rooms = {}
for l in open(WORK + '/sweep/rooms.txt'):
    m = re.match(r's(\w\w) (i\d\d)\s+room (\d+)-(\d+) x (\d+)-(\d+)', l)
    if m and m.group(1).upper() in stages:
        k = (m.group(1).upper(),) + tuple(int(m.group(j)) for j in range(3, 7))
        rooms.setdefault(k, m.group(2))


def glide(item):
    (S, x0, x1, y0, y1), tag = item
    lines = ['load %s/sweep/s%s_%s.st' % (WORK, S, tag)]
    rows = list(range(y0 * 256 + 0x30, y1 * 256 + 0x100, ROW))
    for n, y in enumerate(rows):
        xs = list(range(x0 * 256 + 0x18, x1 * 256 + 0xF0, SPEED))
        if n % 2: xs.reverse()
        for i, x in enumerate(xs):
            lines += ['poke D53A %02X' % (y >> 8), 'poke D53B %02X' % (y & 255), 'poke D53C %02X' % (x >> 8), 'poke D53D %02X' % (x & 255), 'run 1']
            if i % 6 == 0: lines.append('peek C000 256')
    out = subprocess.run([DRIVE, WORK + '/wl2.gbc', '-'], input='\n'.join(lines) + '\n', capture_output=True, text=True).stdout
    found = {}
    for l in out.splitlines():
        if not l.startswith('C000:'): continue
        b = [int(v, 16) for v in l.split()[1:]]
        for i in range(8):
            s = b[32 * i: 32 * i + 32]
            if s[0] & 0x80:
                found.setdefault(s[7], set()).add(((s[3] | s[4] << 8) & ~15, (s[5] | s[6] << 8) & ~15, s[0x1E] | s[0x1F] << 8, tag))
    return S, found


tot = collections.defaultdict(dict)
with ThreadPoolExecutor(os.cpu_count()) as pool:
    for S, found in pool.map(glide, sorted(rooms.items())):
        for t, ps in found.items(): tot[S].setdefault(t, set()).update(ps)
for S in stages:
    for t in sorted(tot[S]):
        if WANT is not None and t != WANT: continue
        ps = sorted(tot[S][t])
        print('stage %s type %02X: %d, e.g. %s' % (S, t, len(ps), ' '.join('y%04X x%04X ptr %04X (%s)' % p for p in ps[:3])))
