"""Summary of tests/roomlink.py's sweep/link.txt: rooms checked, the MAP's match with the game (lowest first), a section
that isn't the game's, no MAP, ALL short of the rooms, page errors.
  python3 tests/linkreport.py [N_LOWEST]
"""
import os, re, sys
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
n = int(sys.argv[1]) if len(sys.argv) > 1 else 12
rooms, bad, ms = 0, [], []
for l in open(WORK + '/sweep/link.txt').read().splitlines():
    if ' ALL ' in l:
        m = re.search(r'places (\d+) of (\d+)', l)
        if m.group(1) != m.group(2) or 'errors []' not in l or 'names 1' not in l: bad.append(l)
        continue
    rooms += 1
    if 'MAP NONE' in l or '(game' in l or 'errors 0' not in l or 'names 1' not in l or 'play 1' not in l:
        bad.append(l)
    m = re.search(r'map vs game ([\d.]+)', l)
    if m: ms.append((float(m.group(1)), l))
ms.sort()
print('rooms', rooms, ' problems', len(bad))
for b in bad: print('  ', b)
print('match: lowest %.3f  median %.3f' % (ms[0][0], ms[len(ms) // 2][0]), ' below 0.85:', sum(1 for m in ms if m[0] < 0.85))
for m, l in ms[:n]: print('  ', l)
