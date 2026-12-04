"""Every object type (slot +7) seen while Wario is walked over a grid in each sweep room of the given stages, with
where it was (level pixels): finds objects such as type $41, the one that ends a stage down its secret route
(34:61F8 / 34:441A: `ldh a,($FF87); cp $41`; HRAM $FF80-$FF9F is the object being run, a copy of its slot).
  python3 tools/re/objtypes.py STAGES_HEX,... [TYPE_HEX] [STEP_HEX]
"""
import os, sys, re, subprocess, collections
from concurrent.futures import ThreadPoolExecutor
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
DRIVE = os.path.expanduser('~/.cache/wl2-dual-build/out/host/drive')
stages = [s.upper() for s in sys.argv[1].split(',')]
WANT = int(sys.argv[2], 16) if len(sys.argv) > 2 and sys.argv[2] not in ('', '-') else None
STEP = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x30
rooms = []
for l in open(WORK + '/sweep/rooms.txt'):
    m = re.match(r's(\w\w) (i\d\d)\s+room (\d+)-(\d+) x (\d+)-(\d+)', l)
    if m and m.group(1).upper() in stages: rooms.append((m.group(1).upper(), m.group(2)) + tuple(int(m.group(k)) for k in range(3, 7)))


def walk(r):
    S, tag, x0, x1, y0, y1 = r
    lines = ['load %s/sweep/s%s_%s.st' % (WORK, S, tag)]
    for y in range(y0 * 256 + 0x30, y1 * 256 + 0x100, STEP):
        for x in range(x0 * 256 + 0x20, x1 * 256 + 0x100, STEP):
            lines += ['load %s/sweep/s%s_%s.st' % (WORK, S, tag),       # fresh each time: Wario poked into a wall can die
                      'poke D53A %02X' % (y >> 8), 'poke D53B %02X' % (y & 255), 'poke D53C %02X' % (x >> 8), 'poke D53D %02X' % (x & 255),
                      'run 20', 'peek C000 256']
    out = subprocess.run([DRIVE, WORK + '/wl2.gbc', '-'], input='\n'.join(lines) + '\n', capture_output=True, text=True).stdout
    found = {}
    for l in out.splitlines():
        if not l.startswith('C000:'): continue
        b = [int(v, 16) for v in l.split()[1:]]
        for i in range(8):
            s = b[32 * i: 32 * i + 32]
            if s[0] & 0x80:
                found.setdefault(s[7], set()).add(((s[3] | s[4] << 8) & ~15, (s[5] | s[6] << 8) & ~15, s[0x1E] | s[0x1F] << 8))
    return r, found


tot = collections.defaultdict(dict)
with ThreadPoolExecutor(os.cpu_count()) as pool:
    for (S, tag, *_), found in pool.map(walk, rooms):
        for t, ps in found.items(): tot[S].setdefault(t, set()).update(ps)
for S in stages:
    for t in sorted(tot[S]):
        if WANT is not None and t != WANT: continue
        ps = sorted(tot[S][t])
        print('stage %s type %02X: %d sightings, e.g. %s' % (S, t, len(ps), ' '.join('y%04X x%04X ptr %04X' % p for p in ps[:4])))
