"""Walk Wario through every room of a stage (poking his position over a grid, from each room sweep state) so every object
there wakes, with the opcode tracer on: which object routines run where, and whether any $C6A7 writer's page runs.
  python3 tools/re/roomwalk.py STAGE_HEX [STEP]
Reads $WL2_WORK/sweep/rooms.txt for each state's room (X pages, Y pages).
"""
import os, sys, re, subprocess, collections
from concurrent.futures import ThreadPoolExecutor
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
DRIVE = os.path.expanduser('~/.cache/wl2-dual-build/out/host/drive')
WRITERS = ['24:41AA', '33:59E2', '33:649D', '33:6C99', '33:6FCE', '33:7E29', '34:4422', '34:4A68', '34:581A', '34:6206']
S = sys.argv[1].upper(); STEP = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x60
rooms = []
for l in open(WORK + '/sweep/rooms.txt'):
    m = re.match(r's(\w\w) (i\d\d)\s+room (\d+)-(\d+) x (\d+)-(\d+)', l)
    if m and m.group(1).upper() == S: rooms.append((m.group(2), int(m.group(3)), int(m.group(4)), int(m.group(5)), int(m.group(6))))
seen = set(); uniq = []
for r in rooms:
    if r[1:] not in seen: seen.add(r[1:]); uniq.append(r)
pat = re.compile(r'^(3[0-4]):([0-9A-F]{4})')


def walk(r):
    tag, x0, x1, y0, y1 = r
    lines = ['load %s/sweep/s%s_%s.st' % (WORK, S.lower() if False else S, tag), 'trace C6A7 C6A7 50 /dev/stderr', 'pctrace /dev/stdout 400000000']
    for y in range(y0 * 256 + 0x40, y1 * 256 + 0x100, STEP):
        for x in range(x0 * 256 + 0x20, x1 * 256 + 0x100, STEP):
            lines += ['poke D53A %02X' % (y >> 8), 'poke D53B %02X' % (y & 255), 'poke D53C %02X' % (x >> 8), 'poke D53D %02X' % (x & 255), 'run 12']
    p = subprocess.Popen([DRIVE, WORK + '/wl2.gbc', '-'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    p.stdin.write('\n'.join(lines) + '\n'); p.stdin.close()
    pages = collections.Counter(); hits = set()
    for l in p.stdout:
        m = pat.match(l)
        if m:
            k = m.group(1) + ':' + m.group(2); pages[k[:5]] += 1
            if k in WRITERS: hits.add(k)
    err = p.stderr.read(); p.wait()
    return r, pages, hits, [l for l in err.splitlines() if l and not l.startswith(('fps', 'frames'))]


with ThreadPoolExecutor(os.cpu_count()) as pool:
    for (tag, x0, x1, y0, y1), pages, hits, tr in pool.map(walk, uniq):
        near = [w for w in WRITERS if w[:5] in pages]
        banks = collections.Counter()
        for k, n in pages.items(): banks[k[:2]] += n
        print('%s room x %d-%d y %d-%d  banks %s  writer pages: %s  writes: %s  C6A7 trace: %s' % (
            tag, x0, x1, y0, y1, dict(banks), ' '.join(near) or '-', ' '.join(sorted(hits)) or '-', '; '.join(tr[:3]) or '-'))
        odd = sorted(k for k in pages if k[:2] in ('33', '34'))
        if odd: print('    bank 33/34 pages:', ' '.join(odd))
