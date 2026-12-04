"""The report card's trigger: $D521 (endings) and $D522-$D528 (stages cleared) watched frame by frame over the corpus
(flashtest.py's input, WIDE VIEW 256 and ENEMIES AT THE EDGE on), plus any extra states named on the command line.
Prints every frame where those bytes change, with the game's mode and screen, so a change that isn't a real clear
(a byte reused, a reload) shows.

  python3 tests/endingtest.py [EVERY] [FRAMES] [extra.st ...]
"""
import glob, os, sys, subprocess
from concurrent.futures import ThreadPoolExecutor

WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
ROM = os.environ.get('WL2_ROM', WORK + '/wl2.gbc')
DRIVE = os.environ.get('DRIVE', os.path.expanduser('~/.cache/wl2-dual-build/out/host/drive'))
EVERY = int(sys.argv[1]) if len(sys.argv) > 1 else 4
FRAMES = int(sys.argv[2]) if len(sys.argv) > 2 else 900
EXTRA = sys.argv[3:]


def pad(i):
    return 'RA' if i % 40 >= 30 else 'U' if i % 120 < 6 else 'D' if i % 240 < 4 else 'R'


def one(st):
    lines = ['oc 1', 'view 256', 'load ' + st, 'wake 1', 'peek D521 8', 'peek C6F1 2']
    for i in range(FRAMES):
        lines += ['run 1 ' + pad(i), 'peek D521 8', 'peek C6F1 2']
    out = subprocess.run([DRIVE, ROM, '-'], input='\n'.join(lines) + '\n', capture_output=True, text=True, cwd=WORK).stdout
    vals, modes = [], []
    for l in out.splitlines():
        if l.startswith('D521:'): vals.append(l.split(':', 1)[1].split())
        elif l.startswith('C6F1:'): modes.append(''.join(l.split(':', 1)[1].split()))
    ch = []
    for f in range(1, len(vals)):
        if vals[f] != vals[f - 1]:
            ch.append('  frame %d mode/screen %s: %s -> %s' % (f, modes[f] if f < len(modes) else '?',
                                                               ' '.join(vals[f - 1]), ' '.join(vals[f])))
    return os.path.basename(st), vals[0] if vals else None, ch


states = sorted(glob.glob(WORK + '/corpus/s*.st'))[::EVERY] + EXTRA
n_ch = 0
with ThreadPoolExecutor(3) as ex:
    for name, first, ch in ex.map(one, states):
        if ch:
            n_ch += 1
            print(name, 'start', ' '.join(first or []))
            for c in ch[:12]: print(c)
print('states', len(states), 'with a change:', n_ch)
