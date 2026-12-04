"""ENEMIES AT THE EDGE (native/wake.c) over the corpus: every Nth state played with flashtest.py's input, WIDE VIEW 256,
once with the game's own wake distance and once with the patch. Counts objects woken, wake-ups that found every slot
taken (the object stays waiting), side sprite pixels (objects drawn in the wide sides), wide frames, the self-check's
wrong pixels, and the game's mode at the end (the same play should reach the same places).

  python3 tests/waketest.py [EVERY] [FRAMES]
"""
import glob, os, sys, subprocess
from concurrent.futures import ThreadPoolExecutor

WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
ROM = os.environ.get('WL2_ROM', WORK + '/wl2.gbc')
DRIVE = os.environ.get('DRIVE', os.path.expanduser('~/.cache/wl2-dual-build/out/host/drive'))
EVERY = int(sys.argv[1]) if len(sys.argv) > 1 else 4
FRAMES = int(sys.argv[2]) if len(sys.argv) > 2 else 900


def pad(i):
    return 'RA' if i % 40 >= 30 else 'U' if i % 120 < 6 else 'D' if i % 240 < 4 else 'R'


def one(args):
    st, wake = args
    lines = ['oc 1', 'view 256', 'load ' + st, 'wake %d' % wake, 'spawns']
    for i in range(FRAMES):
        lines += ['run 1 ' + pad(i), 'wideinfo']
    lines += ['spawns', 'peek C6F1 2', 'peek D53A 4']
    out = subprocess.run([DRIVE, ROM, '-'], input='\n'.join(lines) + '\n', capture_output=True, text=True, cwd=WORK).stdout
    r = {'ok': 0, 'full': 0, 'side': 0, 'wide': 0, 'bad': 0, 'end': ''}
    sp = [l for l in out.splitlines() if l.startswith('spawns')]
    if sp:
        f = sp[-1].split(); r['ok'] = int(f[1]); r['full'] = int(f[3])
    for l in out.splitlines():
        if l.startswith('wide '):
            f = l.split()
            if int(f[1]) > 160: r['wide'] += 1
            r['side'] += int(f[4]); r['bad'] += int(f[7])
        elif l.startswith('C6F1:') or l.startswith('D53A:'):
            r['end'] += l.split(':')[1].strip() + ' '
    return os.path.basename(st), wake, r


states = sorted(glob.glob(WORK + '/corpus/s*.st'))[::EVERY]
jobs = [(s, w) for s in states for w in (0, 1)]
res = {}
with ThreadPoolExecutor(3) as ex:
    for name, wake, r in ex.map(one, jobs):
        res[(name, wake)] = r
tot = {0: dict(ok=0, full=0, side=0, wide=0, bad=0), 1: dict(ok=0, full=0, side=0, wide=0, bad=0)}
same_end = 0
for s in states:
    n = os.path.basename(s)
    a, b = res[(n, 0)], res[(n, 1)]
    for w, r in ((0, a), (1, b)):
        for k in tot[w]: tot[w][k] += r[k]
    same_end += a['end'] == b['end']
    if b['full'] > a['full'] or b['bad'] > a['bad'] + 50:
        print('%s  off: woken %d full %d side %d bad %d | on: woken %d full %d side %d bad %d | end %s / %s' %
              (n, a['ok'], a['full'], a['side'], a['bad'], b['ok'], b['full'], b['side'], b['bad'], a['end'], b['end']))
for w in (0, 1):
    print('%-4s woken %d, slots full %d, side sprite pixels %d, wide frames %d, wrong pixels %d' %
          ('off' if w == 0 else 'on', tot[w]['ok'], tot[w]['full'], tot[w]['side'], tot[w]['wide'], tot[w]['bad']))
print('states', len(states), 'ending in the same mode and place:', same_end)
