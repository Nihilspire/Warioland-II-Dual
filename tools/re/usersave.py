"""Boot with the user's battery save and go through the title to see what Continue offers."""
import sys, os
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, sheet, WORK

S = WORK + '/smoke/user'
os.makedirs(S, exist_ok=True)
lines = [f'sramload {WORK}/user.srm', 'oc 1', 'run 1500']
shots = []
def shot(n):
    lines.extend([f'shot {S}/{n}.ppm', 'peek C6F1 3', 'peek D510 1'])
    shots.append(f'{S}/{n}.ppm')
shot('t0')
lines += ['tap T', 'run 120']; shot('t1')
lines += ['run 120']; shot('t2')
lines += ['tap A', 'run 120']; shot('t3')
lines += ['run 200']; shot('t4')
lines += [f'save {WORK}/st/user_t4.st']
lines += ['tap A', 'run 200']; shot('t5')
lines += ['run 200']; shot('t6')
lines += [f'save {WORK}/st/user_t6.st', f'dump {S}/t6.bin']
print(run(lines))
sheet(shots, S + '/sheet.png', cols=4)
