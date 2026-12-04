"""A few CPU addresses in every corpus dump, one line per stage (the values seen across its dumps).
  python3 tools/re/peekall.py FF87 C6A7 ...
"""
import os, sys, glob, collections
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
ads = [int(a, 16) for a in sys.argv[1:]]
vals = collections.defaultdict(lambda: [set() for _ in ads])
for f in sorted(glob.glob(WORK + '/corpus/s*_*.bin')):
    s = int(os.path.basename(f)[1:3], 16); d = open(f, 'rb').read(0x10000)
    for i, a in enumerate(ads): vals[s][i].add(d[a])


def name(s):
    if s < 0x19: return '%d-%d' % (s // 5 + 1, s % 5 + 1)
    if s < 0x32: return '?%d-%d' % ((s - 0x19) // 5 + 1, (s - 0x19) % 5 + 1)
    return 'TA'


for s in sorted(vals):
    print('%-5s' % name(s), '  '.join('%04X=%s' % (a, ','.join('%02X' % v for v in sorted(vs))) for a, vs in zip(ads, vals[s])))
