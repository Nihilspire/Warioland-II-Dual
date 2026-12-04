"""Where enemies first show up, with and without ENEMIES AT THE EDGE: over corpus states played with flashtest.py's input
(WIDE VIEW 256), each object that appears in the draw list for the first time, its X from the camera (0-159 the Game
Boy's screen; the wide picture's sides reach about -48 and 207 when centred). Prints a histogram per side.
  python3 tools/re/firstseen.py [EVERY] [FRAMES]
"""
import glob, os, sys, subprocess, collections
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import DRIVE, ROM, WORK

EVERY = int(sys.argv[1]) if len(sys.argv) > 1 else 8
FRAMES = int(sys.argv[2]) if len(sys.argv) > 2 else 900


def pad(i):
    return 'RA' if i % 40 >= 30 else 'U' if i % 120 < 6 else 'D' if i % 240 < 4 else 'R'


def one(args):
    st, wake = args
    lines = ['oc 1', 'view 256', 'load ' + st, 'wake %d' % wake]
    for i in range(FRAMES):
        lines += ['run 1 ' + pad(i), 'peek FFAF 2', 'wideobjs', 'echo ---']
    out = subprocess.run([DRIVE, ROM, '-'], input='\n'.join(lines) + '\n', capture_output=True, text=True, cwd=WORK).stdout
    firsts, prev, camx = [], [], 0
    cur = []
    for l in out.splitlines():
        if l.startswith('FFAF:'):
            f = l.split(); camx = int(f[1], 16) << 8 | int(f[2], 16)
        elif l.startswith('obj '):
            f = l.split(); cur.append((int(f[5]), int(f[7])))          # x, y
        elif l.startswith('---'):
            for (x, y) in cur:                                          # new: nothing within 12 px of it last frame
                if not any(abs(x - px) < 12 and abs(y - py) < 12 for (px, py) in prev):
                    firsts.append(x - camx)
            prev, cur = cur, []
    return wake, firsts


states = sorted(glob.glob(WORK + '/corpus/s*.st'))[::EVERY]
hist = {0: collections.Counter(), 1: collections.Counter()}
with ThreadPoolExecutor(3) as ex:
    for wake, firsts in ex.map(one, [(s, w) for s in states for w in (0, 1)]):
        for d in firsts:
            hist[wake][(d // 16) * 16] += 1
for w in (0, 1):
    right = sorted((k, v) for k, v in hist[w].items() if k >= 144)
    left = sorted((k, v) for k, v in hist[w].items() if k < 16)
    print('wake', 'on ' if w else 'off', 'first seen, right side (x from camera: count):', right)
    print('        left side:', left)
