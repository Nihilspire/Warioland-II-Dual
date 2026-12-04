"""Summary of tests/roomsweep.py's sweep/rooms.txt: per stage the rooms in the ROM's table against the rooms reached,
pages that didn't reach play, frames not wide in play, and the worst self-check results.
  python3 tests/sweepreport.py
"""
import os, re, sys, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools', 're'))
from drv import WORK
from rooms import rooms

lines = open(WORK + '/sweep/rooms.txt').read().splitlines()
reached = collections.defaultdict(set)
problems, tot = [], collections.Counter()
for l in lines:
    s = int(l[1:3], 16); name = l[4:9].strip()
    m = re.search(r'room (\d+)-(\d+) x (\d+)-(\d+)', l)
    if not m:
        problems.append(l); continue
    reached[s].add(tuple(int(v) for v in m.groups()))
    n = dict(re.findall(r'(play|wide|notwide|checked|wrong|sprites|unmatched) (\d+)', l))
    n = {k: int(v) for k, v in n.items()}
    for k, v in n.items(): tot[k] += v
    tot['rooms tried'] += 1
    if n['notwide'] or n['play'] < 60 or n['wrong'] > 0.001 * n['checked'] or n['unmatched'] > 0.01 * max(1, n['sprites']):
        problems.append(l)
missing = []
for s in sorted(set(int(l[1:3], 16) for l in lines)):
    want = set((b[0], b[2], b[1], b[3]) for b in rooms(s) if b[2] <= 10 and b[3] <= 6)
    miss = want - reached[s]; extra = reached[s] - want
    print('s%02X rooms %2d reached %2d%s%s' % (s, len(want), len(want & reached[s]),
          ('  MISSING ' + ' '.join('%d-%d x %d-%d' % b for b in sorted(miss))) if miss else '',
          ('  (also ' + ' '.join('%d-%d x %d-%d' % b for b in sorted(extra)) + ')') if extra else ''))
    missing += [(s, b) for b in miss]
print()
print('TOTAL', dict(tot))
print('missing rooms:', len(missing))
print('flagged:', len(problems))
for p in problems: print('  ', p)
