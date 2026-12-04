"""Which rooms run the code that sends a stage down its secret route ($C6A7 low nibble 2, tools/re/routewriters.py):
each state is played FRAMES frames with the opcode tracer on; a writer counts as present when its own routine's page
(256 bytes) ran. Default states: the room sweep's ($WL2_WORK/sweep/sSS_iNN.st, one per room landing).
  python3 tools/re/routecode.py [STAGES_HEX,...] [FRAMES]
"""
import os, sys, glob, re, subprocess
from concurrent.futures import ThreadPoolExecutor
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
DRIVE = os.path.expanduser('~/.cache/wl2-dual-build/out/host/drive')
ROM = WORK + '/wl2.gbc'
WRITERS = ['24:41AA', '33:59E2', '33:649D', '33:6C99', '33:6FCE', '33:7E29', '34:4422', '34:4A68', '34:581A', '34:6206']
stages = [s.upper() for s in sys.argv[1].split(',')] if len(sys.argv) > 1 else None
FRAMES = int(sys.argv[2]) if len(sys.argv) > 2 else 120
pat = re.compile(rb'^(2[04]|3[0-4]):([0-9A-F]{4})')


def one(st):
    pages = set(); hits = set()
    script = 'load %s\npctrace /dev/stdout 30000000\nrun %d\n' % (st, FRAMES)
    p = subprocess.Popen([DRIVE, ROM, '-'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    out, _ = p.communicate(script.encode())
    for l in out.split(b'\n'):
        m = pat.match(l)
        if m:
            k = m.group(1).decode() + ':' + m.group(2).decode()
            pages.add(k[:5])
            if k in WRITERS: hits.add(k)
    return os.path.basename(st)[:-3], pages, hits


files = sorted(f for f in glob.glob(WORK + '/sweep/s*_i*.st') if not stages or os.path.basename(f)[1:3].upper() in stages)
with ThreadPoolExecutor(os.cpu_count()) as pool:
    for name, pages, hits in pool.map(one, files):
        near = [w for w in WRITERS if w[:5] in pages]
        if near or hits: print(name, 'writer pages:', ' '.join(near), '| writes ran:', ' '.join(sorted(hits)) or '-')
print(len(files), 'states')
