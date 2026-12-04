"""When does the stage's coin count (D50E/D50F, BCD) go down? Play corpus states (run right, jump) and print every frame
where it drops, with Wario's animation (C750), the game state and the drop."""
import sys, os, glob, subprocess
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import DRIVE, ROM, WORK


def bcd(v): return (v >> 4) * 10 + (v & 15)


def one(st):
    lines = ['oc 1', f'load {st}']
    for i in range(1500):
        b = 'RA' if i % 40 >= 30 else ('R' if (i // 300) % 2 == 0 else 'L')
        lines += [f'run 1 {b}', 'peek C6F1 2', 'peek D50E 2', 'peek C750 1']
    out = subprocess.run([DRIVE, ROM, '-'], input='\n'.join(lines) + '\n', capture_output=True, text=True, cwd=WORK).stdout.splitlines()
    rows = []
    for k in range(0, len(out) - 2, 3):
        if not out[k].startswith('C6F1'):
            continue
        st_ = [int(x, 16) for x in out[k].split()[1:]]
        co = [int(x, 16) for x in out[k + 1].split()[1:]]
        an = int(out[k + 2].split()[1], 16)
        rows.append((st_, bcd(co[0]) * 100 + bcd(co[1]), an))
    drops = []
    for i in range(1, len(rows)):
        if rows[i][1] < rows[i - 1][1]:
            drops.append((i, rows[i - 1][1], rows[i][1], '%02X' % rows[i][2], '%02X %02X' % tuple(rows[i][0])))
    return os.path.basename(st), drops


states = sorted(glob.glob(WORK + '/corpus/s*_04.st'))[:30]
with ThreadPoolExecutor(3) as ex:
    for name, drops in ex.map(one, states):
        if drops:
            print(name, drops[:6])
