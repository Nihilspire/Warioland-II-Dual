"""WIDE VIEW test (Wario Land 2 Dual): play every stage's corpus states with WIDE VIEW on and check each frame.

  python3 tests/widetest.py [WIDTH] [FRAMES]     (default 256, 240 frames from each state)

For every frame: is it wide, and (test builds' self-check) the level model drawn under the middle against the hardware's
own picture, wherever no sprite or window is: any difference means the sides are placed or coloured wrong. Reads the
corpus states in $WL2_WORK/corpus (tools/re/corpus.py). Prints per stage: frames, wide frames, pixels checked, wrong.
"""
import sys, os, glob, subprocess, collections
from concurrent.futures import ThreadPoolExecutor

WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
ROM = os.environ.get('WL2_ROM', WORK + '/wl2.gbc')
DRIVE = os.environ.get('DRIVE', os.path.expanduser('~/.cache/wl2-dual-build/out/host/drive'))
WIDTH = int(sys.argv[1]) if len(sys.argv) > 1 else 256
FRAMES = int(sys.argv[2]) if len(sys.argv) > 2 else 240


def one(st):
    lines = ['oc 1', f'view {WIDTH}', f'load {st}']
    for i in range(FRAMES):
        b = 'RA' if i % 40 >= 30 else 'R'
        lines += [f'run 1 {b}', 'peek C6F1 2', 'wideinfo']
    p = subprocess.run([DRIVE, ROM, '-'], input='\n'.join(lines) + '\n', capture_output=True, text=True, cwd=WORK)
    res = []
    state = None
    for l in p.stdout.splitlines():
        if l.startswith('C6F1:'):
            state = l.split()[1:3]
        elif l.startswith('wide '):
            f = l.split()
            res.append((state, int(f[1]), int(f[2]), int(f[6]), int(f[7]), int(f[9]), int(f[10])))
    return os.path.basename(st), res, p.returncode


states = sorted(glob.glob(WORK + '/corpus/s*.st'))
per = collections.defaultdict(lambda: [0, 0, 0, 0, 0, 0, 0])   # frames, in level, wide, checked, wrong, sprites, unmatched
bad_frames = []
with ThreadPoolExecutor(3) as ex:
    for name, res, rc in ex.map(one, states):
        if rc:
            print('DRIVER FAILED', name, rc)
        k = name[:3]
        for i, (state, w, left, n, bad, sn, sbad) in enumerate(res):
            per[k][0] += 1
            if state and state[0] == '03' and state[1][1] == '1':
                per[k][1] += 1
            if w > 160:
                per[k][2] += 1
                per[k][3] += n
                per[k][4] += bad
                per[k][5] += sn
                per[k][6] += sbad
                if bad:
                    bad_frames.append((name, i, n, bad))
tot = [sum(v[i] for v in per.values()) for i in range(7)]
for k in sorted(per):
    print(k, 'frames %d in-level %d wide %d checked %d wrong %d | sprites %d unmatched %d' % tuple(per[k]))
print('TOTAL frames %d in-level %d wide %d checked %d wrong %d | sprites %d unmatched %d' % tuple(tot))
print('frames with wrong pixels:', len(bad_frames))
for b in bad_frames[:30]:
    print('  ', b)
