"""The object code bank(s) each stage runs ($30-$34), from the room sweep's states played a few frames with the tracer.
  python3 tools/re/objbank.py
"""
import os, glob, re, subprocess, collections
from concurrent.futures import ThreadPoolExecutor
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
DRIVE = os.path.expanduser('~/.cache/wl2-dual-build/out/host/drive')
pat = re.compile(rb'^(3[0-4]):')


def one(st):
    p = subprocess.Popen([DRIVE, WORK + '/wl2.gbc', '-'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    out, _ = p.communicate(('load %s\npctrace /dev/stdout 2000000\nrun 30\n' % st).encode())
    c = collections.Counter(m.group(1).decode() for m in (pat.match(l) for l in out.split(b'\n')) if m)
    return int(os.path.basename(st)[1:3], 16), c


def name(s):
    if s < 0x19: return '%d-%d' % (s // 5 + 1, s % 5 + 1)
    if s < 0x32: return '?%d-%d' % ((s - 0x19) // 5 + 1, (s - 0x19) % 5 + 1)
    return 'TA'


tot = collections.defaultdict(collections.Counter)
with ThreadPoolExecutor(os.cpu_count()) as pool:
    for s, c in pool.map(one, sorted(glob.glob(WORK + '/sweep/s*_i*.st'))): tot[s].update(c)
for s in sorted(tot): print('%-5s %02X' % (name(s), s), ' '.join('%s:%d' % kv for kv in sorted(tot[s].items())))
