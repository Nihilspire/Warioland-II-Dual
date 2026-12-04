"""Where do objects appear and disappear relative to the screen? Play corpus states and watch the 8 slots each frame:
a slot that becomes active (flags 0 -> nonzero) or inactive; histogram of the object's screen x (world x - camera x) then.
Objects appearing or vanishing at screen x in -48..0 or 160..208 would do so inside WIDE VIEW's sides (at 256 wide)."""
import sys, os, glob, subprocess, collections
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import DRIVE, ROM, WORK

FR = int(sys.argv[1]) if len(sys.argv) > 1 else 200


def one(st):
    lines = ['oc 1', f'load {st}']
    for i in range(FR):
        b = 'RA' if i % 40 >= 30 else 'R'
        lines += [f'run 1 {b}', 'peek C000 256', 'peek FFAD 4']
    p = subprocess.run([DRIVE, ROM, '-'], input='\n'.join(lines) + '\n', capture_output=True, text=True, cwd=WORK)
    rows, cur = [], []
    for l in p.stdout.splitlines():
        if l.startswith('C000:'):
            cur = [int(x, 16) for x in l.split()[1:]]
        elif l.startswith('FFAD:'):
            v = [int(x, 16) for x in l.split()[1:]]
            rows.append((cur, v[0] << 8 | v[1], v[2] << 8 | v[3]))
    return os.path.basename(st), rows


app = collections.Counter(); gone = collections.Counter()
examples = []
states = sorted(glob.glob(WORK + '/corpus/s*_0[048].st'))
with ThreadPoolExecutor(3) as ex:
    for name, rows in ex.map(one, states):
        for t in range(1, len(rows)):
            a, cy, cx = rows[t - 1]
            b, _, _ = rows[t]
            if not a or not b:
                continue
            for i in range(8):
                fa, fb = a[32 * i], b[32 * i]
                if fa and not fb:
                    x = a[32 * i + 5] | a[32 * i + 6] << 8
                    sx = x - cx
                    gone[sx // 16 * 16] += 1
                    if -48 <= sx < 0 or 160 <= sx < 208:
                        examples.append(('gone', name, t, i, sx))
                if fb and not fa:
                    x = b[32 * i + 5] | b[32 * i + 6] << 8
                    sx = x - cx
                    app[sx // 16 * 16] += 1
print('appear at screen x (16 px bins):', sorted(app.items()))
print('vanish at screen x (16 px bins):', sorted(gone.items()))
print('vanished inside the sides:', len(examples), examples[:20])
