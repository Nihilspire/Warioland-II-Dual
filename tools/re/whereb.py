"""Walk a sweep room on a grid and say at which Wario positions a given bank's code runs, with the object slots then.
  python3 tools/re/whereb.py sSS_iNN BANK_HEX [STEP_HEX]
"""
import os, sys, re, subprocess
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
DRIVE = os.path.expanduser('~/.cache/wl2-dual-build/out/host/drive')
tag, BANK = sys.argv[1], sys.argv[2].upper(); STEP = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x40
S, I = tag[1:3].upper(), tag[4:]
for l in open(WORK + '/sweep/rooms.txt'):
    m = re.match(r's(\w\w) (i\d\d)\s+room (\d+)-(\d+) x (\d+)-(\d+)', l)
    if m and m.group(1).upper() == S and m.group(2) == I: x0, x1, y0, y1 = [int(m.group(k)) for k in range(3, 7)]
lines = ['load %s/sweep/%s.st' % (WORK, tag)]
pos = []
for y in range(y0 * 256, y1 * 256 + 0x100, STEP):
    for x in range(x0 * 256, x1 * 256 + 0x100, STEP):
        pos.append((y, x))
        lines += ['poke D53A %02X' % (y >> 8), 'poke D53B %02X' % (y & 255), 'poke D53C %02X' % (x >> 8), 'poke D53D %02X' % (x & 255),
                  'pctrace /dev/stdout 400000', 'run 10', 'peek D53A 4', 'peek C000 256']
out = subprocess.run([DRIVE, WORK + '/wl2.gbc', '-'], input='\n'.join(lines) + '\n', capture_output=True, text=True).stdout
k = 0; pcs = set()
for l in out.splitlines():
    if l.startswith(BANK + ':'): pcs.add(l.split()[0])
    elif l.startswith('D53A:'): now = l
    elif l.startswith('C000:'):
        if pcs:
            b = [int(v, 16) for v in l.split()[1:]]
            objs = ['%04X@%04X,%04X' % (b[32*i+0x1E] | b[32*i+0x1F] << 8, b[32*i+3] | b[32*i+4] << 8, b[32*i+5] | b[32*i+6] << 8) for i in range(8) if b[32*i] & 0x80]
            print('poked y %04X x %04X  (%s)  %d %s pcs, e.g. %s  objs %s' % (pos[k][0], pos[k][1], now, len(pcs), BANK, ' '.join(sorted(pcs)[:6]), ' '.join(objs)))
        pcs = set(); k += 1
