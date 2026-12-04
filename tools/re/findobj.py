"""Walk a sweep room (as roomwalk.py) and list every object slot seen, by its routine pointer (+$1E/$1F) and its bytes,
with its level position, to find an object (e.g. the one whose routine is in a given page).
  python3 tools/re/findobj.py sSS_iNN [STEP]
"""
import os, sys, re, subprocess
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
DRIVE = os.path.expanduser('~/.cache/wl2-dual-build/out/host/drive')
tag = sys.argv[1]; STEP = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x40
S, I = tag[1:3].upper(), tag[4:]
room = None
for l in open(WORK + '/sweep/rooms.txt'):
    m = re.match(r's(\w\w) (i\d\d)\s+room (\d+)-(\d+) x (\d+)-(\d+)', l)
    if m and m.group(1).upper() == S and m.group(2) == I: room = [int(m.group(k)) for k in range(3, 7)]
x0, x1, y0, y1 = room
lines = ['load %s/sweep/%s.st' % (WORK, tag)]
for y in range(y0 * 256 + 0x40, y1 * 256 + 0x100, STEP):
    for x in range(x0 * 256 + 0x20, x1 * 256 + 0x100, STEP):
        lines += ['poke D53A %02X' % (y >> 8), 'poke D53B %02X' % (y & 255), 'poke D53C %02X' % (x >> 8), 'poke D53D %02X' % (x & 255), 'run 24', 'peek C000 256']
out = subprocess.run([DRIVE, WORK + '/wl2.gbc', '-'], input='\n'.join(lines) + '\n', capture_output=True, text=True).stdout
seen = {}
for l in out.splitlines():
    if not l.startswith('C000:'): continue
    b = [int(v, 16) for v in l.split()[1:]]
    for i in range(8):
        s = b[32 * i: 32 * i + 32]
        if not s[0] & 0x80: continue
        ptr = s[0x1E] | s[0x1F] << 8; y = s[3] | s[4] << 8; x = s[5] | s[6] << 8
        key = (ptr, y & ~15, x & ~15)
        if key not in seen: seen[key] = s
for (ptr, y, x), s in sorted(seen.items()):
    print('ptr %04X  y %04X x %04X  (block col %d row %d)  ' % (ptr, y, x, x // 16, y // 16) + ' '.join('%02X' % v for v in s))
