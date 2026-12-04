"""Corpus states where flashtest.py's input (run right, jump, Up now and then, Down now and then) reaches a door or pipe
step ($C6F2 $12, $14, $32) or a loading step mid-stage ($20, $30, $40, or $10 after play). Prints the state, the frame of
the first such step and the steps seen, for transition.py's FT:N program.
  python3 tools/re/finddoors.py [EVERY] [FRAMES]
"""
import glob, os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import run, WORK

every = int(sys.argv[1]) if len(sys.argv) > 1 else 1
frames = int(sys.argv[2]) if len(sys.argv) > 2 else 900


def pad(i):
    return 'RA' if i % 40 >= 30 else 'U' if i % 120 < 6 else 'D' if i % 240 < 4 else 'R'


def one(st):
    lines = ['load ' + st]
    for i in range(frames):
        lines += ['run 1 ' + pad(i), 'peek C6F1 2']
    seq = [tuple(l.split()[1:3]) for l in run(lines).splitlines() if l.startswith('C6F1:')]
    first, steps = None, []
    for i, (m, s) in enumerate(seq):
        if not steps or steps[-1][1:] != (m, s):
            steps.append((i, m, s))
        v = int(s, 16)
        if first is None and m == '03' and (v in (0x12, 0x14, 0x32) or (v & 15) == 0 and i > 0 and int(seq[i - 1][1], 16) & 15 == 1):
            first = i
    return os.path.basename(st), first, steps


states = sorted(glob.glob(WORK + '/corpus/*.st'))[::every]
with ThreadPoolExecutor(3) as ex:
    for name, first, steps in ex.map(one, states):
        if first is not None:
            print(name, first, ' '.join('%d:%s%s' % s for s in steps[:12]), flush=True)
